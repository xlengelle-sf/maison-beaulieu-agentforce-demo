require('dotenv').config();
const express = require('express');
const fetch = require('node-fetch');
const path = require('path');
const fs = require('fs');

const app = express();
app.use(express.json());
app.use(express.static(path.join(__dirname, 'public')));

const catalog = JSON.parse(fs.readFileSync(path.join(__dirname, 'catalog.json'), 'utf8'));

// Config
const SF_INSTANCE_URL = process.env.SF_INSTANCE_URL || '';
const SF_CONSUMER_KEY = process.env.SF_CONSUMER_KEY || '';
const SF_CONSUMER_SECRET = process.env.SF_CONSUMER_SECRET || '';
const ANTHROPIC_API_KEY = process.env.ANTHROPIC_API_KEY || '';

// A2A Proxy config for experience delegation
const A2A_PROXY_URL = process.env.A2A_PROXY_URL || 'https://YOUR-A2A-PROXY.herokuapp.com';
const A2A_PROXY_KEY = process.env.A2A_PROXY_KEY || '';

let sfToken = null;
let sfTokenExpiry = 0;
const sessions = {};

// ============================================================
// SALESFORCE TOKEN MANAGEMENT
// ============================================================
async function getSfToken() {
  if (sfToken && Date.now() < sfTokenExpiry) return sfToken;
  if (!SF_CONSUMER_KEY || !SF_CONSUMER_SECRET) return null;
  const res = await fetch(`${SF_INSTANCE_URL}/services/oauth2/token`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
    body: new URLSearchParams({
      grant_type: 'client_credentials',
      client_id: SF_CONSUMER_KEY,
      client_secret: SF_CONSUMER_SECRET
    })
  });
  const data = await res.json();
  if (data.access_token) {
    sfToken = data.access_token;
    sfTokenExpiry = Date.now() + 3500000;
    console.log('SF token refreshed');
    return sfToken;
  }
  console.error('SF token error:', data);
  return null;
}

// ============================================================
// SALESFORCE APEX RECOMMENDER
// ============================================================
async function callSfRecommender(customerRequest, maxBudget, categoryFilter, customerEmail) {
  const token = await getSfToken();
  if (!token) return null;
  const input = { customerRequest, numRecommendations: 5 };
  if (maxBudget) input.maxBudget = maxBudget;
  if (categoryFilter) input.categoryFilter = categoryFilter;
  if (customerEmail) input.customerEmail = customerEmail;
  try {
    const res = await fetch(
      `${SF_INSTANCE_URL}/services/data/v62.0/actions/custom/apex/MaisonBeaulieuRecommender`,
      { method: 'POST', headers: { 'Authorization': `Bearer ${token}`, 'Content-Type': 'application/json' },
        body: JSON.stringify({ inputs: [input] }) }
    );
    const data = await res.json();
    const output = data[0]?.outputValues;
    if (output?.recommendedProductsJson) {
      return {
        products: JSON.parse(output.recommendedProductsJson),
        occasion: output.detectedOccasion,
        style: output.detectedStyle,
        summary: output.recommendationSummary,
        customerName: output.customerName || null,
        preferencesApplied: output.preferencesApplied || false
      };
    }
  } catch (err) { console.error('SF Recommender error:', err.message); }
  return null;
}

// ============================================================
// SALESFORCE APEX PRODUCT COMPARE
// ============================================================
async function callSfCompare(product1Name, product2Name) {
  const token = await getSfToken();
  if (!token) return null;
  try {
    const res = await fetch(
      `${SF_INSTANCE_URL}/services/data/v62.0/actions/custom/apex/MaisonBeaulieuProductCompare`,
      { method: 'POST', headers: { 'Authorization': `Bearer ${token}`, 'Content-Type': 'application/json' },
        body: JSON.stringify({ inputs: [{ product1Name, product2Name }] }) }
    );
    const data = await res.json();
    const output = data[0]?.outputValues;
    if (output?.comparisonJson) {
      const parsed = JSON.parse(output.comparisonJson);
      return { product1: parsed.product1 || null, product2: parsed.product2 || null,
               product1Found: output.product1Found, product2Found: output.product2Found };
    }
  } catch (err) { console.error('SF Compare error:', err.message); }
  return null;
}

// ============================================================
// A2A EXPERIENCE CURATOR (via proxy delegate)
// ============================================================
async function callExperienceCurator(message) {
  if (!A2A_PROXY_KEY) return null;
  try {
    const res = await fetch(`${A2A_PROXY_URL}/api/v1/delegate`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json', 'X-API-Key': A2A_PROXY_KEY },
      body: JSON.stringify({ agentAlias: 'tourism-curator', message })
    });
    const data = await res.json();
    if (data.status === 'completed' && data.response) {
      const parsed = JSON.parse(data.response);
      return {
        introduction: parsed.introduction || '',
        capsules: (parsed.capsules || []).map(c => ({ ...c, type: 'experience', category: c.category || 'Experience' }))
      };
    }
  } catch (err) { console.error('[A2A] Experience curator error:', err.message); }
  return null;
}

// ============================================================
// EMAIL EXTRACTION FROM CONVERSATION
// ============================================================
function extractEmailFromConversation(history, currentMessage) {
  // Check current message first
  const emailRegex = /[\w.-]+@[\w.-]+\.\w{2,}/g;
  const currentMatch = currentMessage.match(emailRegex);
  if (currentMatch) return currentMatch[0];
  // Check conversation history (most recent first)
  for (let i = history.length - 1; i >= 0; i--) {
    const msg = history[i];
    if (msg.role === 'user' && typeof msg.content === 'string') {
      const match = msg.content.match(emailRegex);
      if (match) return match[0];
    }
  }
  return null;
}

// ============================================================
// LLM-BASED INTENT CLASSIFICATION (replaces keyword matching)
// ============================================================
function stripAccents(str) {
  return str.normalize('NFD').replace(/[\u0300-\u036f]/g, '');
}

async function classifyIntent(message, conversationHistory) {
  // Build known products list from conversation history
  const knownProducts = [];
  for (const msg of conversationHistory) {
    if (msg.role === 'assistant' && msg._products) {
      for (const p of msg._products) {
        knownProducts.push(p.name);
      }
    }
  }

  // Build a compact conversation summary for context
  const recentHistory = conversationHistory.slice(-8).map(m => {
    const role = m.role === 'user' ? 'Customer' : 'Advisor';
    const text = typeof m.content === 'string' ? m.content.slice(0, 200) : '';
    return `${role}: ${text}`;
  }).join('\n');

  const classificationPrompt = `You are an intent classifier for a luxury fashion shopping assistant (Maison Beaulieu).
Given the conversation history and the customer's latest message, classify the intent.

CONVERSATION SO FAR:
${recentHistory || '(first message)'}

PRODUCTS PREVIOUSLY RECOMMENDED IN THIS SESSION:
${knownProducts.length > 0 ? knownProducts.join(', ') : '(none yet)'}

CUSTOMER'S NEW MESSAGE: "${message}"

Classify into EXACTLY ONE intent:
- "products" → customer wants product recommendations (clothing, shoes, bags, accessories, fragrances, home)
- "experiences" → customer wants experience recommendations (restaurants, tours, hotels, cultural activities)
- "both" → customer wants both products AND experiences
- "comparison" → customer wants to compare two specific products (they mention comparing, "vs", or refer to specific items to compare)
- "refine" → customer provides personal info (email, name, preferences) and wants previous recommendations refined/updated
- "customer_care" → customer has an after-sales issue: complaint, defect, return, repair, refund, quality problem, damaged item, broken item, wrong size, exchange, warranty, missing order, late delivery, dissatisfaction with a purchase

CRITICAL RULES:
- "customer_care" if the customer mentions ANY after-sales problem, complaint, issue with a past purchase, return request, repair need, or dissatisfaction. This takes priority over other intents when a problem/complaint is clearly expressed.
- "comparison" ONLY if the customer explicitly asks to compare/contrast two products. Mentioning preferences, refining, or asking for new recommendations is NOT a comparison.
- If the customer provides their email and asks to refine/update/personalize recommendations, that is "refine" (NOT comparison).
- "refine" should be treated same as "products" but signals that the customer wants updated results based on new context.

If intent is "comparison", also extract the two product names. If the customer refers to them indirectly ("the first two", "ces deux modèles"), resolve them from the PRODUCTS PREVIOUSLY RECOMMENDED list.

Respond with ONLY a JSON object, no markdown, no explanation:
{"intent": "products|experiences|both|comparison|refine|customer_care", "product1": "name or null", "product2": "name or null"}`;

  try {
    const resp = await fetch('https://api.anthropic.com/v1/messages', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json', 'x-api-key': ANTHROPIC_API_KEY, 'anthropic-version': '2023-06-01' },
      body: JSON.stringify({
        model: 'claude-haiku-4-5-20251001', max_tokens: 150,
        messages: [{ role: 'user', content: classificationPrompt }]
      })
    });
    const data = await resp.json();
    const text = data.content?.[0]?.text || '';
    const clean = text.replace(/```json|```/g, '').trim();
    const parsed = JSON.parse(clean);
    console.log(`[Intent] LLM classified: ${JSON.stringify(parsed)}`);
    return parsed;
  } catch (err) {
    console.error('[Intent] LLM classification failed, falling back:', err.message);
    // Minimal fallback — just return products
    return { intent: 'products', product1: null, product2: null };
  }
}

// ============================================================
// ENDPOINTS
// ============================================================
app.get('/api/catalog', (req, res) => res.json(catalog));

// Deeplink endpoint — fetches a single product by ProductCode (or Name as fallback) via Apex
// MaisonBeaulieuProductDetail. Used when the frontend is opened with ?product=<code>.
app.get('/api/product/:code', async (req, res) => {
  const code = (req.params.code || '').trim();
  if (!code) return res.status(400).json({ error: 'code required' });

  const token = await getSfToken();
  if (!token) return res.status(503).json({ error: 'Salesforce token unavailable' });

  try {
    // Exact match by ProductCode via SOQL — that's all we need; the Apex action does
    // fuzzy name matching which is wrong for a deeplink endpoint (e.g. 'INVALID' would
    // match 'Trench Invalides'). Deeplinks are generated by the Agent with real codes.
    const soql = `SELECT Id, Name, ProductCode, Family, Description, Short_Description__c, Image_URL__c, Item_MSRP__c FROM Product2 WHERE ProductCode='${code.replace(/'/g, "\\'")}' AND IsActive=true LIMIT 1`;
    const sfRes = await fetch(
      `${SF_INSTANCE_URL}/services/data/v62.0/query?q=${encodeURIComponent(soql)}`,
      { headers: { 'Authorization': `Bearer ${token}` } }
    );
    const sfData = await sfRes.json();
    const p = (sfData.records && sfData.records[0]) || null;
    if (!p) return res.status(404).json({ error: 'Product not found', code });

    return res.json({
      name: p.Name,
      productCode: p.ProductCode,
      category: p.Family,
      imageUrl: p.Image_URL__c,
      price: p.Item_MSRP__c,
      description: p.Description,
      shortDescription: p.Short_Description__c
    });
  } catch (err) {
    console.error('[/api/product] error:', err.message);
    return res.status(500).json({ error: err.message });
  }
});

app.post('/api/chat', async (req, res) => {
  const { message, sessionId } = req.body;
  if (!message) return res.status(400).json({ error: 'Message required' });

  res.setHeader('Content-Type', 'text/event-stream');
  res.setHeader('Cache-Control', 'no-cache');
  res.setHeader('Connection', 'keep-alive');
  res.flushHeaders();

  try {
    if (!sessions[sessionId]) sessions[sessionId] = { history: [] };
    const session = sessions[sessionId];

    // LLM-based intent classification (replaces all keyword matching)
    const classified = await classifyIntent(message, session.history);
    const intent = classified.intent;

    if (intent === 'customer_care') {
      console.log(`[Router] CUSTOMER_CARE detected for: "${message.slice(0, 60)}..."`);
      session.history.push({ role: 'user', content: message });
      const customerEmail = extractEmailFromConversation(session.history, message);
      res.write(`data: ${JSON.stringify({
        type: 'customer_care_trigger',
        initialMessage: message,
        customerEmail: customerEmail || null
      })}\n\n`);
    } else if (intent === 'comparison' && classified.product1 && classified.product2) {
      console.log(`[Router] COMPARISON: "${classified.product1}" vs "${classified.product2}"`);
      session.history.push({ role: 'user', content: message });

      res.write(`data: ${JSON.stringify({ type: 'source', engine: 'salesforce-apex', intent: 'comparison' })}\n\n`);

      // Fetch both products from Salesforce
      const compareResult = await callSfCompare(classified.product1, classified.product2);

      if (compareResult && compareResult.product1 && compareResult.product2) {
        // Generate comparison narrative with Claude
        const narrative = await generateComparisonNarrative(
          compareResult.product1, compareResult.product2, session.history
        );

        res.write(`data: ${JSON.stringify({
          type: 'comparison',
          product1: compareResult.product1,
          product2: compareResult.product2,
          narrative
        })}\n\n`);

        session.history.push({ role: 'assistant', content: `Comparison: ${compareResult.product1.name} vs ${compareResult.product2.name}. ${narrative}` });
      } else {
        // Products not found — send error text
        const notFound = [];
        if (!compareResult?.product1) notFound.push(classified.product1);
        if (!compareResult?.product2) notFound.push(classified.product2);
        const errMsg = `I couldn't find ${notFound.join(' and ')} in our catalog. Could you check the product names?`;
        res.write(`data: ${JSON.stringify({ type: 'text', content: errMsg })}\n\n`);
        session.history.push({ role: 'assistant', content: errMsg });
      }
    } else {
      // Normal flow: products / experiences / both / refine
      const effectiveIntent = (intent === 'refine') ? 'products' : intent;
      console.log(`[Router] Intent: ${intent} (effective: ${effectiveIntent}) for: "${message.slice(0, 60)}..."`);

      let sfProducts = null;
      let dataSource = 'local-catalog';
      // Extract email from conversation for CRM personalization
      const customerEmail = extractEmailFromConversation(session.history, message);
      if (customerEmail) console.log(`[CRM] Email detected: ${customerEmail}`);
      
      if ((effectiveIntent === 'products' || effectiveIntent === 'both') && SF_CONSUMER_KEY) {
        sfProducts = await callSfRecommender(message, null, null, customerEmail);
        if (sfProducts) { dataSource = 'salesforce-apex'; }
      }

      let experiences = null;
      if (effectiveIntent === 'experiences' || effectiveIntent === 'both') {
        experiences = await callExperienceCurator(message);
      }

      res.write(`data: ${JSON.stringify({
        type: 'source', engine: dataSource, intent,
        sfOrg: dataSource === 'salesforce-apex' ? SF_INSTANCE_URL : null,
        occasion: sfProducts?.occasion || null,
        productCount: sfProducts?.products?.length || 0,
        experienceCount: experiences?.capsules?.length || 0,
        customerName: sfProducts?.customerName || null,
        preferencesApplied: sfProducts?.preferencesApplied || false
      })}\n\n`);

      await handleClaudeWithSfData(message, sessionId, sfProducts, res, experiences);
    }
  } catch (err) {
    console.error('Chat error:', err);
    res.write(`data: ${JSON.stringify({ type: 'error', content: 'An error occurred.' })}\n\n`);
  }
  res.write('data: [DONE]\n\n');
  res.end();
});

// ============================================================
// GENERATE COMPARISON NARRATIVE
// ============================================================
async function generateComparisonNarrative(product1, product2, history) {
  const systemPrompt = `You are the Personal Shopping Advisor for Maison Beaulieu, a prestigious Parisian luxury house.
You are comparing two products for a client. Write an insightful, elegant comparison.

Product 1: ${product1.name} — ${product1.category} — $${product1.price}
Description: ${product1.description || product1.shortDescription}

Product 2: ${product2.name} — ${product2.category} — $${product2.price}
Description: ${product2.description || product2.shortDescription}

Write a comparison in flowing prose (MAX 600 characters). Cover:
- What makes each piece unique
- Which occasions or styles each suits best
- How they differ in silhouette, material, or character
Do NOT use bullet points. Write sensory, evocative language. Be balanced — don't declare a winner.
ALWAYS respond in ENGLISH.`;

  const messages = history.slice(-6).filter(m => m.role === 'user' || m.role === 'assistant')
    .map(m => ({ role: m.role, content: typeof m.content === 'string' ? m.content : '' }));
  messages.push({ role: 'user', content: `Compare ${product1.name} and ${product2.name}` });

  try {
    const response = await fetch('https://api.anthropic.com/v1/messages', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json', 'x-api-key': ANTHROPIC_API_KEY, 'anthropic-version': '2023-06-01' },
      body: JSON.stringify({ model: 'claude-sonnet-4-20250514', max_tokens: 500, system: systemPrompt, messages })
    });
    const data = await response.json();
    return data.content?.[0]?.text || 'A beautiful comparison of two exceptional pieces.';
  } catch (err) {
    console.error('Claude comparison error:', err.message);
    return 'Two exceptional pieces from our collection, each with its own distinctive character.';
  }
}

// ============================================================
// CLAUDE WITH SALESFORCE DATA
// ============================================================
async function handleClaudeWithSfData(message, sessionId, sfProducts, res, experiences) {
  if (!sessions[sessionId]) sessions[sessionId] = { history: [] };
  const session = sessions[sessionId];
  session.history.push({ role: 'user', content: message });

  const productNames = sfProducts ? sfProducts.products.slice(0, 5).map(p => p.name).join(', ') : '';
  const productContext = sfProducts
    ? `THESE ARE THE EXACT PRODUCTS ALREADY SELECTED (do NOT change them):
${JSON.stringify(sfProducts.products, null, 0)}
Product names: ${productNames}
Detected occasion: ${sfProducts.occasion || 'general'}
Detected gender: ${sfProducts.detectedGender || 'unisex'}`
    : `FULL PRODUCT CATALOG (select the 3-5 most relevant):
${JSON.stringify(catalog, null, 0)}`;

  const systemPrompt = `You are the Personal Shopping Advisor for Maison Beaulieu, a prestigious Parisian luxury house.

${productContext}
${experiences ? `
CURATED EXPERIENCES (already selected by our specialist):
Introduction: ${experiences.introduction}
These experiences complement the products — reference them naturally if relevant.` : ''}

YOUR JOB: Write a short, personalized style recommendation (MAX 500 characters, NEVER more).
${sfProducts?.customerName ? `- You are speaking with ${sfProducts.customerName}, a valued client. Address them by first name.` : '- Address the customer warmly and personally based on their request.'}
${sfProducts?.preferencesApplied ? '- These products have been personalized based on their CRM style preferences. Mention that the selection was tailored to their taste.' : ''}
- You may mention 2-3 product names from the selection to create desire.
${experiences ? '- If experiences are provided, you may briefly mention them. ONLY reference experiences from the list above — NEVER invent experiences that are not listed.' : ''}
- Use sensory language: fabrics, colors, textures, how they will feel wearing these pieces.
- Stay under 500 characters total. Count carefully. This is a HARD limit.
- Do NOT use bullet points or lists. Write flowing prose.
- If the customer wants to compare products, tell them they can ask to compare any two items by name.
- NEVER mention or invent experiences, cities, or activities that are not in the CURATED EXPERIENCES list above. If no experiences are provided, do NOT suggest any.

Then output on a new line:
###PRODUCTS###${sfProducts ? JSON.stringify(sfProducts.products) : '[select 3-5 products as JSON]'}###ENDPRODUCTS###

${sfProducts ? 'Copy the EXACT product JSON above.' : 'Select 3-5 relevant products as JSON array.'}
ALWAYS respond in ENGLISH regardless of the customer's language. MAX 500 characters for the text.`;

  const response = await fetch('https://api.anthropic.com/v1/messages', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json', 'x-api-key': ANTHROPIC_API_KEY, 'anthropic-version': '2023-06-01' },
    body: JSON.stringify({
      model: 'claude-sonnet-4-20250514', max_tokens: 1500, system: systemPrompt,
      messages: session.history.slice(-10).map(m => ({ role: m.role, content: typeof m.content === 'string' ? m.content : '' })),
      stream: true
    })
  });

  let fullText = '';
  const reader = response.body;
  let buffer = '';

  await new Promise((resolve, reject) => {
    reader.on('data', (chunk) => {
      buffer += chunk.toString();
      const lines = buffer.split('\n');
      buffer = lines.pop();
      for (const line of lines) {
        if (!line.startsWith('data: ')) continue;
        const data = line.slice(6).trim();
        if (data === '[DONE]') { resolve(); return; }
        try {
          const parsed = JSON.parse(data);
          if (parsed.type === 'content_block_delta' && parsed.delta?.text) {
            const chunk = parsed.delta.text;
            const prevLen = fullText.length;
            fullText += chunk;
            if (fullText.includes('###PRODUCTS###') && !fullText.substring(0, prevLen).includes('###PRODUCTS###')) {
              const beforeMarker = chunk.split('###PRODUCTS###')[0];
              if (beforeMarker.trim()) res.write(`data: ${JSON.stringify({ type: 'text', content: beforeMarker })}\n\n`);
            } else if (!fullText.includes('###PRODUCTS###')) {
              res.write(`data: ${JSON.stringify({ type: 'text', content: chunk })}\n\n`);
            }
          }
          if (parsed.type === 'message_stop') { resolve(); return; }
        } catch (e) {}
      }
    });
    reader.on('end', resolve);
    reader.on('error', reject);
  });

  // Send products
  if (sfProducts && sfProducts.products.length > 0) {
    res.write(`data: ${JSON.stringify({ type: 'products', items: sfProducts.products, source: 'salesforce-apex', sfOrgId: '00DXXXXXXXXXXXXXXX' })}\n\n`);
    // Store product names in history for comparison lookups
    const historyEntry = session.history[session.history.length - 1] || {};
    if (historyEntry.role === 'user') {
      // Tag the next assistant message with products
      session._pendingProducts = sfProducts.products;
    }
  } else {
    const match = fullText.match(/###PRODUCTS###([\s\S]*?)###ENDPRODUCTS###/);
    if (match) {
      try { res.write(`data: ${JSON.stringify({ type: 'products', items: JSON.parse(match[1].trim()), source: 'local-catalog' })}\n\n`); }
      catch (e) {}
    }
  }

  // Send experiences
  if (experiences && experiences.capsules && experiences.capsules.length > 0) {
    res.write(`data: ${JSON.stringify({ type: 'experiences', items: experiences.capsules, introduction: experiences.introduction, source: 'a2a-tourism-curator' })}\n\n`);
  }

  const cleanText = fullText.replace(/###PRODUCTS###[\s\S]*?(###ENDPRODUCTS###)?/g, '').trim();
  const assistantEntry = { role: 'assistant', content: cleanText };
  // Attach products metadata for comparison intent resolution
  if (sfProducts && sfProducts.products.length > 0) {
    assistantEntry._products = sfProducts.products;
  }
  if (session._pendingProducts) {
    assistantEntry._products = session._pendingProducts;
    delete session._pendingProducts;
  }
  session.history.push(assistantEntry);
}

// ============================================================
// SALESFORCE CASE CREATOR
// ============================================================
async function callSfCreateCase(customerEmail, subject, description, productName, orderReference, preferredResolution, priority) {
  const token = await getSfToken();
  if (!token) return null;
  const input = { customerEmail, subject, description };
  if (productName) input.productName = productName;
  if (orderReference) input.orderReference = orderReference;
  if (preferredResolution) input.preferredResolution = preferredResolution;
  if (priority) input.priority = priority;
  try {
    const res = await fetch(
      `${SF_INSTANCE_URL}/services/data/v62.0/actions/custom/apex/MaisonBeaulieuCaseCreator`,
      { method: 'POST', headers: { 'Authorization': `Bearer ${token}`, 'Content-Type': 'application/json' },
        body: JSON.stringify({ inputs: [input] }) }
    );
    const data = await res.json();
    const output = data[0]?.outputValues;
    if (output) {
      return { caseNumber: output.caseNumber, caseId: output.caseId, emailSent: output.emailSent, errorMessage: output.errorMessage };
    }
  } catch (err) { console.error('SF Case Creator error:', err.message); }
  return null;
}

// ============================================================
// CUSTOMER CARE ENDPOINT
// ============================================================
app.post('/api/customer-care', async (req, res) => {
  const { message, sessionId, careHistory } = req.body;
  if (!message) return res.status(400).json({ error: 'Message required' });

  try {
    // Build the conversation context for Claude
    const history = (careHistory || []).map(m => ({ role: m.role, content: m.content }));
    
    // Also check main session for any email
    const mainSession = sessions[sessionId] || { history: [] };
    let knownEmail = extractEmailFromConversation(mainSession.history, '');
    // Also scan care history for email
    const emailRegex = /[\w.-]+@[\w.-]+\.\w{2,}/g;
    for (const m of [...history, { role: 'user', content: message }]) {
      const match = (m.content || '').match(emailRegex);
      if (match) knownEmail = match[0];
    }

    // Determine what info we have
    const allMessages = history.map(m => `${m.role === 'user' ? 'Customer' : 'Advisor'}: ${m.content}`).join('\n');

    const systemPrompt = `You are the Customer Care advisor for Maison Beaulieu, a prestigious Parisian luxury house.
You are helping a customer with an after-sales issue inside a dedicated support conversation.

YOUR ROLE:
- Be warm, empathetic, and professional — this is a luxury brand
- Qualify the customer's issue step by step
- You need these key pieces of information before creating a case:
  1. Customer email (REQUIRED — without this you cannot create a case)
  2. Description of the issue (what happened)
  3. Product concerned (if applicable)
  4. Order reference (if they have one)
  5. Preferred resolution (repair, exchange, refund, or other)

CONVERSATION SO FAR:
${allMessages || '(new conversation)'}
${knownEmail ? `KNOWN EMAIL FROM SESSION: ${knownEmail}` : ''}

RULES:
- If you DON'T have the customer's email yet, ask for it politely
- If you have enough information (at minimum: email + issue description), you may propose to create the case
- When you have enough info and want to create the case, end your response with the JSON marker below
- Do NOT mention "case" or "ticket" system internals — say "register your request" or "open a file"
- Keep responses under 300 characters
- Write in ENGLISH
- Be empathetic: "I completely understand", "I'm sorry to hear that", etc.

When ready to create a case, append EXACTLY this (on a new line after your text):
###CREATECASE###{"email":"...","subject":"short subject","description":"full description","productName":"...or null","orderReference":"...or null","preferredResolution":"...or null","priority":"Medium or High"}###ENDCASE###

ONLY output this marker when you have at minimum the email AND a clear description of the issue.`;

    const claudeMessages = [...history, { role: 'user', content: message }];

    const response = await fetch('https://api.anthropic.com/v1/messages', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json', 'x-api-key': ANTHROPIC_API_KEY, 'anthropic-version': '2023-06-01' },
      body: JSON.stringify({
        model: 'claude-haiku-4-5-20251001', max_tokens: 600, system: systemPrompt, messages: claudeMessages
      })
    });
    const data = await response.json();
    const fullText = data.content?.[0]?.text || 'I apologize, could you please repeat your concern?';

    // Check if Claude wants to create a case — return data to frontend, don't create yet
    const caseMatch = fullText.match(/###CREATECASE###([\s\S]*?)###ENDCASE###/);
    if (caseMatch) {
      const cleanText = fullText.replace(/###CREATECASE###[\s\S]*?###ENDCASE###/, '').trim();
      try {
        const caseData = JSON.parse(caseMatch[1].trim());
        console.log('[CustomerCare] Ready to create case:', JSON.stringify(caseData));
        return res.json({ action: 'ready_to_create', message: cleanText, caseData });
      } catch (parseErr) {
        console.error('[CustomerCare] JSON parse error:', parseErr.message);
      }
    }

    // Normal conversation response
    const cleanText = fullText.replace(/###CREATECASE###[\s\S]*?(###ENDCASE###)?/g, '').trim();
    return res.json({ action: 'converse', message: cleanText });

  } catch (err) {
    console.error('Customer care error:', err);
    return res.json({ action: 'converse', message: 'I apologize for the inconvenience. Could you please describe your concern again?' });
  }
});

// ============================================================
// CREATE CASE ENDPOINT (separate from conversation to avoid timeout)
// ============================================================
app.post('/api/create-case', async (req, res) => {
  const { caseData } = req.body;
  if (!caseData || !caseData.email) return res.status(400).json({ error: 'Case data required' });
  try {
    console.log('[CreateCase] Creating case:', JSON.stringify(caseData));
    const result = await callSfCreateCase(
      caseData.email, caseData.subject, caseData.description,
      caseData.productName, caseData.orderReference,
      caseData.preferredResolution, caseData.priority
    );
    if (result && result.caseNumber) {
      console.log(`[CreateCase] Case created: #${result.caseNumber}, email sent: ${result.emailSent}`);
      return res.json({ success: true, caseNumber: result.caseNumber, caseId: result.caseId, emailSent: result.emailSent });
    }
    return res.json({ success: false, error: result?.errorMessage || 'Unknown error' });
  } catch (err) {
    console.error('[CreateCase] Error:', err.message);
    return res.json({ success: false, error: err.message });
  }
});

// ============================================================
// SERVER START
// ============================================================
const PORT = process.env.PORT || 3000;
app.listen(PORT, async () => {
  console.log(`Maison Beaulieu on port ${PORT}`);
  console.log(`Catalog: ${catalog.length} products`);
  console.log(`Salesforce: ${SF_CONSUMER_KEY ? 'configured' : 'not configured'}`);
  if (SF_CONSUMER_KEY) {
    const token = await getSfToken();
    console.log(`SF Token: ${token ? 'OK' : 'FAILED'}`);
  }
});
