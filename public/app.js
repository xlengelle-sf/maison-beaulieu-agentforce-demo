// ============================================================
// MAISON BEAULIEU — Adaptive Shopping Frontend v3
// ============================================================
const sessionId = 'mb-' + Math.random().toString(36).substr(2, 9);
let currentProducts = [];
let previousState = null;
let basketItems = [];
let careHistory = [];
let careOpen = false;

function showToast(msg) {
  let t = document.querySelector('.toast-notification');
  if (!t) { t = document.createElement('div'); t.className = 'toast-notification'; document.body.appendChild(t); }
  t.textContent = msg; t.classList.add('show');
  setTimeout(() => t.classList.remove('show'), 2500);
}
function showAccountToast() { showToast('Account — Coming soon'); }
function showBasketToast() {
  if (basketItems.length === 0) { showToast('Your shopping bag is empty'); return; }
  showToast(`${basketItems.length} item${basketItems.length > 1 ? 's' : ''} in your bag`);
}
function addToBasket(name, price) {
  basketItems.push({ name, price });
  document.getElementById('basket-count').textContent = basketItems.length;
  showToast(`${name} added to bag`);
} // Track state before comparison

function setState(state) {
  document.querySelectorAll('.page-state').forEach(s => s.classList.remove('active'));
  const el = document.getElementById(state + '-state');
  if (el) el.classList.add('active');
}

document.getElementById('chat-input').addEventListener('keydown', e => {
  if (e.key === 'Enter') sendMessage();
});

// ============================================================
// CHAT + SSE
// ============================================================
async function sendMessage() {
  const input = document.getElementById('chat-input');
  const message = input.value.trim();
  if (!message) return;
  input.value = '';
  addChatMsg('you', message);
  // Don't go to loading state yet — wait for source event to know if it's a comparison

  try {
    const response = await fetch('/api/chat', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ message, sessionId })
    });
    const reader = response.body.getReader();
    const decoder = new TextDecoder();
    let buffer = '';
    let recoText = '';
    let productsReceived = false;

    while (true) {
      const { done, value } = await reader.read();
      if (done) break;
      buffer += decoder.decode(value, { stream: true });
      const lines = buffer.split('\n');
      buffer = lines.pop();

      for (const line of lines) {
        if (!line.startsWith('data: ')) continue;
        const data = line.slice(6).trim();
        if (data === '[DONE]') continue;
        try {
          const parsed = JSON.parse(data);

          if (parsed.type === 'source') {
            window._lastSource = parsed;
            if (parsed.intent !== 'comparison') {
              setState('loading'); // Only show loading for full curation, not comparisons
            }
            showSourceIndicator(parsed);
          }

          if (parsed.type === 'text') {
            if (!recoText && !productsReceived) setState('recommendation');
            recoText += parsed.content;
            let clean = recoText;
            const markerIdx = clean.indexOf('###PRODUCTS###');
            if (markerIdx >= 0) clean = clean.substring(0, markerIdx);
            clean = clean.replace(/#{1,3}(P(R(O(D(U(C(T(S)?)?)?)?)?)?)?)?$/g, '').trim();
            document.getElementById('reco-text').textContent = clean;
          }

          if (parsed.type === 'products' && parsed.items) {
            productsReceived = true;
            currentProducts = parsed.items;
            await sleep(600);
            renderProducts(parsed.items);
            setState('products');
          }

          if (parsed.type === 'experiences' && parsed.items) {
            await sleep(productsReceived ? 400 : 600);
            renderExperiences(parsed.items, parsed.introduction);
            if (!productsReceived) setState('products');
          }

          // COMPARISON RESULT
          if (parsed.type === 'comparison') {
            await sleep(300);
            showComparison(parsed.product1, parsed.product2, parsed.narrative);
          }

          // CUSTOMER CARE TRIGGER
          if (parsed.type === 'customer_care_trigger') {
            await sleep(300);
            openCare(parsed.initialMessage, parsed.customerEmail);
          }

          if (parsed.type === 'error') {
            addChatMsg('agent', parsed.content);
            setState('welcome');
          }
        } catch (e) {}
      }
    }
    if (recoText && !productsReceived) {
      addChatMsg('agent', recoText.replace(/###PRODUCTS###[\s\S]*/g, '').trim());
    }
  } catch (err) {
    console.error(err);
    setState('welcome');
  }
}

// ============================================================
// PRODUCT RENDERING
// ============================================================
function renderProducts(products) {
  const grid = document.getElementById('product-grid');
  grid.innerHTML = '';
  products.forEach(p => {
    const card = document.createElement('div');
    card.className = 'product-card';
    card.onclick = () => showDetail(p);
    const cat = p.category || '';
    card.innerHTML = `
      <img src="${p.imageUrl}" alt="${p.name}" loading="lazy"
           onerror="this.onerror=null;this.src=getFallback('${cat.replace(/'/g,'\\&#39;')}')">
      <div class="product-info">
        <p class="p-category">${cat}</p>
        <p class="p-name">${p.name}</p>
        <p class="p-price">$${Number(p.price).toLocaleString()}</p>
        <span class="p-discover">Discover the look →</span>
      </div>`;
    grid.appendChild(card);
  });
  const old = document.getElementById('source-badge-products');
  if (old) old.remove();
  updateOrchestrationBadge();
}

function updateOrchestrationBadge() {
  let badge = document.getElementById('orchestration-badge');
  if (!badge) {
    badge = document.createElement('div');
    badge.id = 'orchestration-badge';
    badge.className = 'source-badge-inline';
    document.getElementById('product-grid').parentElement.appendChild(badge);
  }
  const hasProducts = currentProducts.length > 0;
  const hasExperiences = document.querySelectorAll('.experience-card').length > 0;
  let lines = '<div class="orch-title"><span class="sf-dot"></span> Orchestration done by <strong>Agentforce</strong></div>';
  if (window._lastSource?.customerName) {
    lines += `<div class="orch-line" style="color:var(--gold)"><span class="sf-dot"></span> Personalized for <strong>${window._lastSource.customerName}</strong> · CRM Preferences Applied</div>`;
  }
  if (hasProducts) {
    lines += `<div class="orch-line"><span class="sf-dot"></span> Products curated by <strong>Salesforce Agentforce</strong> · Apex Recommender · ${currentProducts.length} results</div>`;
  }
  if (hasExperiences) {
    lines += `<div class="orch-line"><span class="a2a-dot"></span> Experiences curated by <strong>A2A Tourism Agent</strong> via Agentforce Proxy · ${document.querySelectorAll('.experience-card').length} capsules</div>`;
  }
  badge.innerHTML = lines;
}

// ============================================================
// EXPERIENCE RENDERING
// ============================================================
function renderExperiences(capsules, introduction) {
  const grid = document.getElementById('product-grid');
  capsules.forEach(c => {
    const card = document.createElement('div');
    card.className = 'product-card experience-card';
    card.onclick = () => showExperienceDetail(c);
    card.innerHTML = `
      <div class="exp-badge">${c.subcategory || 'experience'}</div>
      <img src="${c.image}" alt="${c.name}" loading="lazy"
           onerror="this.onerror=null;this.src=getExpFallback('${(c.subcategory||'').replace(/'/g,'\\&#39;')}','${(c.city||'').replace(/'/g,'\\&#39;')}')">
      <div class="product-info">
        <p class="p-category">${c.city || 'Experience'}</p>
        <p class="p-name">${c.name}</p>
        <p class="p-price">${c.price}</p>
        <span class="p-discover">${c.cta_text || 'Discover'} →</span>
      </div>`;
    grid.appendChild(card);
  });
  updateOrchestrationBadge();
}

function showExperienceDetail(c) {
  document.getElementById('detail-img').src = c.image;
  document.getElementById('detail-category').textContent = c.city + ' · ' + (c.subcategory || 'Experience');
  document.getElementById('detail-name').textContent = c.name;
  document.getElementById('detail-price').textContent = c.price;
  document.getElementById('detail-desc').textContent = c.description || '';
  const actions = document.querySelector('.detail-actions');
  if (actions) actions.style.display = 'none';
  let cta = document.getElementById('detail-cta');
  if (!cta) {
    cta = document.createElement('a');
    cta.id = 'detail-cta';
    cta.className = 'detail-cta-btn';
    document.querySelector('.detail-info').appendChild(cta);
  }
  if (c.cta_url) {
    cta.href = c.cta_url; cta.target = '_blank';
    cta.textContent = c.cta_text || 'Book'; cta.style.display = 'inline-block';
  } else { cta.style.display = 'none'; }
  document.getElementById('product-detail').classList.remove('hidden');
}

// ============================================================
// COMPARISON OVERLAY
// ============================================================
function showComparison(p1, p2, narrative) {
  document.getElementById('compare-img-1').src = p1.imageUrl || getFallback(p1.category);
  document.getElementById('compare-name-1').textContent = p1.name;
  document.getElementById('compare-price-1').textContent = '$' + Number(p1.price).toLocaleString();
  document.getElementById('compare-cat-1').textContent = p1.category || '';

  document.getElementById('compare-img-2').src = p2.imageUrl || getFallback(p2.category);
  document.getElementById('compare-name-2').textContent = p2.name;
  document.getElementById('compare-price-2').textContent = '$' + Number(p2.price).toLocaleString();
  document.getElementById('compare-cat-2').textContent = p2.category || '';

  document.getElementById('compare-narrative').textContent = narrative;

  // Show as layover on top of current products (don't change state)
  document.getElementById('comparison-overlay').classList.remove('hidden');
}

function closeComparison() {
  document.getElementById('comparison-overlay').classList.add('hidden');
  if (previousState) setState(previousState);
}

// ============================================================
// DETAIL + RESET + UTILITIES
// ============================================================
function showDetail(p) {
  document.getElementById('detail-img').src = p.imageUrl;
  document.getElementById('detail-category').textContent = p.category || '';
  document.getElementById('detail-name').textContent = p.name;
  document.getElementById('detail-price').textContent = '$' + Number(p.price).toLocaleString();
  document.getElementById('detail-desc').textContent = p.description || p.shortDescription || '';
  const actions = document.querySelector('.detail-actions');
  if (actions) {
    actions.style.display = '';
    actions.innerHTML = `<button class="btn-primary" onclick="addToBasket('${p.name.replace(/'/g,"\\'")}', ${p.price}); closeDetail()">Add to Bag</button>
      <button class="btn-secondary">♡ Wishlist</button>`;
  }
  const cta = document.getElementById('detail-cta');
  if (cta) cta.style.display = 'none';
  document.getElementById('product-detail').classList.remove('hidden');
}
function closeDetail() { document.getElementById('product-detail').classList.add('hidden'); }
document.addEventListener('keydown', e => {
  if (e.key === 'Escape') { closeDetail(); closeComparison(); closeCare(); }
});

function resetToWelcome() {
  setState('welcome');
  document.getElementById('reco-text').textContent = '';
  document.getElementById('product-grid').innerHTML = '';
  document.getElementById('chat-history').innerHTML = '';
  const b = document.getElementById('source-badge-products'); if (b) b.remove();
  const b2 = document.getElementById('source-badge-experiences'); if (b2) b2.remove();
  const b3 = document.getElementById('orchestration-badge'); if (b3) b3.remove();
  const cta = document.getElementById('detail-cta'); if (cta) cta.remove();
  document.getElementById('source-indicator').classList.add('hidden');
  document.getElementById('comparison-overlay').classList.add('hidden');
  currentProducts = [];
  previousState = null;
}

function addChatMsg(role, text) {
  const h = document.getElementById('chat-history');
  const d = document.createElement('div');
  d.className = 'chat-msg';
  d.textContent = role === 'you' ? `You: ${text}` : text;
  h.appendChild(d); h.scrollTop = h.scrollHeight;
}
function sleep(ms) { return new Promise(r => setTimeout(r, ms)); }

// ============================================================
// SOURCE INDICATOR
// ============================================================
function showSourceIndicator(src) {
  if (src.engine !== 'salesforce-apex') return;
  const el = document.getElementById('source-indicator');
  el.classList.remove('hidden', 'fade-out');
  el.innerHTML = `<div class="source-pill sf">
    <span>☁️</span><span class="source-label">Salesforce</span>
    <span class="source-detail">${src.sfOrg || ''}</span></div>`;
  setTimeout(() => el.classList.add('fade-out'), 8000);
}

// ============================================================
// FALLBACK IMAGES
// ============================================================
function getFallback(cat) {
  const m = {
    'Mens Ready-to-Wear':'https://images.unsplash.com/photo-1507679799987-c73779587ccf?w=800&q=80',
    'Womens Ready-to-Wear':'https://images.unsplash.com/photo-1595777457583-95e059d581b8?w=800&q=80',
    'Bags':'https://images.unsplash.com/photo-1584917865442-de89df76afd3?w=800&q=80',
    'Mens Shoes':'https://images.unsplash.com/photo-1614252235316-8c857d38b5f4?w=800&q=80',
    'Womens Shoes':'https://images.unsplash.com/photo-1543163521-1bf539c55dd2?w=800&q=80',
    'Accessories':'https://images.unsplash.com/photo-1524592094714-0f0654e20314?w=800&q=80',
    'Fragrances':'https://images.unsplash.com/photo-1541643600914-78b084683601?w=800&q=80',
    'Home':'https://images.unsplash.com/photo-1555041469-a586c61ea9bc?w=800&q=80'
  };
  return m[cat] || 'https://images.unsplash.com/photo-1441986300917-64674bd600d8?w=800&q=80';
}

function getExpFallback(sub, city) {
  const bySub = {
    'tour':'https://images.unsplash.com/photo-1499856871958-5b9627545d1a?w=800&q=80',
    'restaurant':'https://images.unsplash.com/photo-1414235077428-338989a2e8c0?w=800&q=80',
    'hotel':'https://images.unsplash.com/photo-1566073771259-6a8506099945?w=800&q=80',
    'cultural':'https://images.unsplash.com/photo-1518998053901-5348d3961a04?w=800&q=80',
    'adventure':'https://images.unsplash.com/photo-1533105079780-92b9be482077?w=800&q=80',
    'wellness':'https://images.unsplash.com/photo-1544161515-4ab6ce6db874?w=800&q=80'
  };
  const byCity = {
    'Paris':'https://images.unsplash.com/photo-1502602898536-47ad22581b52?w=800&q=80',
    'New York':'https://images.unsplash.com/photo-1496442226666-8d4d0e62e6e9?w=800&q=80',
    'San Francisco':'https://images.unsplash.com/photo-1501594907352-04cda38ebc29?w=800&q=80'
  };
  return bySub[sub] || byCity[city] || 'https://images.unsplash.com/photo-1502602898536-47ad22581b52?w=800&q=80';
}

// ============================================================
// CUSTOMER CARE POPIN
// ============================================================
function openCare(initialMessage, customerEmail) {
  careHistory = [];
  careOpen = true;
  document.getElementById('care-messages').innerHTML = '';
  document.getElementById('care-confirmation').classList.add('hidden');
  document.getElementById('care-input-row').style.display = '';
  document.getElementById('care-overlay').classList.remove('hidden');
  document.getElementById('care-input').focus();
  // Send the initial message automatically
  if (initialMessage) {
    sendCareMessageText(initialMessage);
  }
}

function closeCare() {
  careOpen = false;
  document.getElementById('care-overlay').classList.add('hidden');
}

function addCareMsg(role, text) {
  const container = document.getElementById('care-messages');
  const div = document.createElement('div');
  div.className = 'care-msg ' + role;
  div.textContent = text;
  container.appendChild(div);
  container.scrollTop = container.scrollHeight;
}

function removeCareTyping() {
  const typing = document.querySelector('.care-msg.typing');
  if (typing) typing.remove();
}

async function showCaseConfirmation(caseNumber, emailSent) {
  await sleep(800);
  document.getElementById('care-messages').style.display = 'none';
  document.getElementById('care-input-row').style.display = 'none';
  const conf = document.getElementById('care-confirmation');
  conf.classList.remove('hidden');
  document.getElementById('care-case-number').textContent = 'Case #' + caseNumber;
  document.getElementById('care-email-sent').textContent = emailSent
    ? 'A confirmation email has been sent to your inbox.'
    : 'Your case has been registered. Our team will contact you shortly.';
  showToast('Case #' + caseNumber + ' created successfully');
}

async function sendCareMessage() {
  const input = document.getElementById('care-input');
  const message = input.value.trim();
  if (!message) return;
  input.value = '';
  await sendCareMessageText(message);
}

async function sendCareMessageText(message) {
  addCareMsg('user', message);
  careHistory.push({ role: 'user', content: message });

  // Show typing indicator
  addCareMsg('typing', 'typing...');

  try {
    const response = await fetch('/api/customer-care', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ message, sessionId, careHistory })
    });
    const data = await response.json();
    removeCareTyping();

    if (data.action === 'case_created') {
      // Direct case created (legacy)
      if (data.message) { addCareMsg('agent', data.message); careHistory.push({ role: 'assistant', content: data.message }); }
      await showCaseConfirmation(data.caseNumber, data.emailSent);
    } else if (data.action === 'ready_to_create') {
      // 2-step: show message, then create case separately
      if (data.message) { addCareMsg('agent', data.message); careHistory.push({ role: 'assistant', content: data.message }); }
      addCareMsg('typing', 'Registering your request with Maison Beaulieu...');
      try {
        const caseResp = await fetch('/api/create-case', {
          method: 'POST', headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ caseData: data.caseData })
        });
        const caseResult = await caseResp.json();
        removeCareTyping();
        if (caseResult.success) {
          await showCaseConfirmation(caseResult.caseNumber, caseResult.emailSent);
        } else {
          addCareMsg('agent', 'I apologize — there was a technical issue creating your case. Please try again.');
        }
      } catch (caseErr) {
        removeCareTyping();
        addCareMsg('agent', 'I apologize — a connection issue occurred. Please try again.');
      }
    } else {
      addCareMsg('agent', data.message);
      careHistory.push({ role: 'assistant', content: data.message });
    }
  } catch (err) {
    removeCareTyping();
    addCareMsg('agent', 'I apologize, a technical issue occurred. Please try again.');
    console.error('Care error:', err);
  }
}

// Allow Enter key in care input
document.getElementById('care-input').addEventListener('keydown', e => {
  if (e.key === 'Enter') sendCareMessage();
});


// ============================================================
// DEEPLINK HANDLER — open product detail overlay when ?product=<code> is present
// (used by the Agentforce 'view_product_detail' action which returns a V6 frontend URL)
// ============================================================
window.addEventListener('DOMContentLoaded', async () => {
  const code = new URLSearchParams(window.location.search).get('product');
  if (!code) return;

  try {
    const r = await fetch(`/api/product/${encodeURIComponent(code)}`);
    if (!r.ok) {
      console.warn(`[deeplink] Product '${code}' not found (HTTP ${r.status})`);
      return;
    }
    const p = await r.json();
    if (!p || !p.name) {
      console.warn('[deeplink] Empty payload for', code);
      return;
    }
    // Push name into currentProducts so reset/utility flows still work
    currentProducts = [p];
    showDetail(p);
    // Clean URL so a refresh doesn't re-open the overlay or pollute history
    if (window.history && window.history.replaceState) {
      window.history.replaceState({}, document.title, window.location.pathname);
    }
  } catch (err) {
    console.error('[deeplink] failed:', err);
  }
});
