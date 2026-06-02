public with sharing class MaisonBeaulieuRecommender {
    
    private static final Map<String, List<String>> OCCASION_KEYWORDS = new Map<String, List<String>>{
        'wedding' => new List<String>{'soie', 'satin', 'costume', 'cravate', 'clutch', 'ivoire', 'champagne', 'elegance', 'ceremonie', 'gala', 'mariage', 'noce', 'marie', 'nuptial', 'bridal', 'ceremony', 'formal', 'wedding', 'elegant', 'refined'},
        'summer' => new List<String>{'lin', 'sandales', 'bermuda', 'polo', 'panama', 'capri', 'lunettes', 'foulard', 'saharienne', 'legere', 'ete', 'summer', 'beach', 'vacances', 'plage', 'soleil', 'riviera', 'espadrille', 'holiday', 'tropical', 'estival', 'mediterranee', 'bord-de-mer'},
        'winter' => new List<String>{'cachemire', 'laine', 'manteau', 'pardessus', 'pull', 'echarpe', 'gants', 'boots', 'plaid', 'cardigan', 'chale', 'wool', 'cashmere', 'coat', 'scarf', 'hiver', 'froid', 'warm', 'winter', 'cold', 'alpaga', 'mohair', 'maille', 'cocooning', 'montagne'},
        'evening' => new List<String>{'soiree', 'gala', 'diner', 'opera', 'nuit', 'cocktail', 'dinner', 'night', 'party', 'black tie', 'glamour', 'stunning', 'dazzle', 'evening'},
        'casual' => new List<String>{'polo', 'bermuda', 'sneakers', 'tote', 't-shirt', 'chino', 'cardigan', 'decontracte', 'weekend', 'brunch', 'casual', 'relaxed', 'everyday', 'comfortable', 'promenade', 'laid-back', 'off-duty', 'effortless'},
        'business' => new List<String>{'blazer', 'costume', 'chemise', 'derby', 'mocassins', 'cravate', 'porte-documents', 'portefeuille', 'gilet', 'office', 'meeting', 'work', 'professional', 'bureau', 'travail', 'reunion'},
        'gift' => new List<String>{'parfum', 'bougie', 'carnet', 'foulard', 'portefeuille', 'bracelet', 'montre', 'etui', 'coffret', 'echarpe', 'cadeau', 'offrir', 'anniversaire', 'gift', 'present', 'birthday', 'christmas'}
    };
    private static final Map<String, List<String>> STYLE_KEYWORDS = new Map<String, List<String>>{
        'classic' => new List<String>{'blazer', 'costume', 'chemise', 'trench', 'derby', 'mocassins', 'portefeuille', 'cravate', 'nacre', 'classique', 'intemporel', 'sobre', 'chic', 'timeless', 'refined', 'elegant', 'classy', 'sophisticated'},
        'boheme' => new List<String>{'blouse', 'besace', 'sandales', 'foulard', 'cardigan', 'organza', 'lavalliere', 'boheme', 'boho', 'flowing', 'free', 'artistic', 'relaxed', 'floral', 'champetre', 'folk', 'liberty', 'broderie', 'crochet', 'imprime'},
        'minimal' => new List<String>{'t-shirt', 'pantalon', 'sneakers', 'tote', 'chino', 'epure', 'essentiel', 'noir', 'blanc', 'moderne', 'simple', 'minimaliste', 'clean', 'minimal', 'understated'},
        'statement' => new List<String>{'montre', 'bracelet', 'pochette', 'clutch', 'metallise', 'or', 'dore', 'cristaux', 'emeraude', 'audacieux', 'original', 'unique', 'bold', 'stunning', 'head-turning', 'fabulous', 'brillante'},
        'champetre' => new List<String>{'campagne', 'champetre', 'bucolique', 'pastoral', 'provencal', 'jardin', 'nature', 'floral', 'liberty', 'imprime', 'broderie', 'countryside', 'garden', 'prairie', 'wildflower', 'printanier', 'rural'},
        'casual_chic' => new List<String>{'decontracte-chic', 'effortless', 'weekend', 'brunch', 'promenade', 'casual-chic', 'parisien', 'essentiel', 'off-duty', 'laid-back', 'relaxed', 'easy', 'everyday chic', 'quotidien'},
        'artisanal' => new List<String>{'crochet', 'fait-main', 'artisanal', 'folk', 'vintage', 'retro', 'osier', 'raphia', 'tresse', 'handmade', 'handcrafted', 'craft', 'woven', 'broderie', 'ceramique'},
        'nature' => new List<String>{'lin', 'coton', 'naturel', 'ecru', 'terre', 'ocre', 'terracotta', 'sauge', 'olive', 'miel', 'camel', 'cognac', 'linen', 'cotton', 'organic', 'earth', 'beige', 'avoine', 'oatmeal'},
        'marin' => new List<String>{'marin', 'mariniere', 'rayure', 'breton', 'nautique', 'bord-de-mer', 'naval', 'sailor', 'stripe', 'navy', 'nautical', 'coastal'}
    };
    private static final Set<String> MENS_CATEGORIES = new Set<String>{'Mens Ready-to-Wear', 'Mens Shoes'};
    private static final Set<String> WOMENS_CATEGORIES = new Set<String>{'Womens Ready-to-Wear', 'Womens Shoes'};
    private static final Set<String> UNISEX_CATEGORIES = new Set<String>{'Bags', 'Accessories', 'Fragrances', 'Home'};
    private static final List<String> STRONG_MENS_SIGNALS = new List<String>{'homme', 'masculin', 'mon mari', 'mon pere', 'mon fils', 'mon frere', 'mon copain', 'pere du marie', 'for him', 'for my husband', 'for my father', 'for a man', 'for my son', 'for my brother', 'for my boyfriend', 'his style', 'he would', 'gentleman', 'monsieur', 'my husband', 'husband', 'mari'};
    private static final List<String> STRONG_WOMENS_SIGNALS = new List<String>{'femme', 'feminin', 'feminine', 'mon epouse', 'ma mere', 'ma fille', 'ma soeur', 'ma copine', 'for her', 'for my wife', 'for my mother', 'for a woman', 'for my daughter', 'for my sister', 'for my girlfriend', 'her style', 'she would', 'madame', 'mademoiselle'};
    private static final List<String> PRODUCT_MENS_SIGNALS = new List<String>{'costume', 'cravate', 'blazer homme', 'noeud papillon', 'boutons de manchette', 'suit', 'tie', 'bow tie', 'cufflinks'};
    private static final List<String> PRODUCT_WOMENS_SIGNALS = new List<String>{'robe', 'jupe', 'escarpin', 'escarpins', 'blouse', 'combinaison', 'dress', 'skirt', 'heels', 'high heels', 'pumps', 'gown', 'blouse', 'mules', 'ballerines', 'ballerina', 'flats', 'cape', 'chemisier', 'brillante', 'fabulous', 'stunning look', 'look feminine'};
    private static final List<String> WEAK_MENS_SIGNALS = new List<String>{'lui', 'mari', 'pere', 'fils', 'men', 'garcon', 'man', 'male', 'his', 'guy'};
    private static final List<String> WEAK_WOMENS_SIGNALS = new List<String>{'elle', 'epouse', 'mere', 'fille', 'women', 'woman', 'lady', 'her', 'she', 'soeur', 'female'};

    public class RecommendationInput {
        @InvocableVariable(label='Customer Request' description='Natural language request' required=true)
        public String customerRequest;
        @InvocableVariable(label='Category Filter' description='Optional category filter' required=false)
        public String categoryFilter;
        @InvocableVariable(label='Max Budget' description='Maximum budget in USD' required=false)
        public Decimal maxBudget;
        @InvocableVariable(label='Number of Recommendations' description='Default 5, max 6' required=false)
        public Integer numRecommendations;
        @InvocableVariable(label='Customer Email' description='Email to lookup CRM preferences' required=false)
        public String customerEmail;
    }
    public class RecommendationOutput {
        @InvocableVariable(label='Recommended Products JSON') public String recommendedProductsJson;
        @InvocableVariable(label='Recommendation Count') public Integer recommendationCount;
        @InvocableVariable(label='Recommendation Summary') public String recommendationSummary;
        @InvocableVariable(label='Detected Occasion') public String detectedOccasion;
        @InvocableVariable(label='Detected Style') public String detectedStyle;
        @InvocableVariable(label='Detected Gender') public String detectedGender;
        @InvocableVariable(label='Customer Name') public String customerName;
        @InvocableVariable(label='Preferences Applied') public Boolean preferencesApplied;
    }

    @InvocableMethod(label='Recommend Maison Beaulieu Products' description='Intelligent product recommendation with cumulative multi-keyword scoring, gender awareness, and CRM preferences.')
    public static List<RecommendationOutput> recommendProducts(List<RecommendationInput> inputs) {
        List<RecommendationOutput> outputs = new List<RecommendationOutput>();
        List<Product2> allProducts = [
            SELECT Id, Name, ProductCode, Family, Description, Short_Description__c, Image_URL__c, Item_MSRP__c,
                   Style_Keywords__c, Fit__c, Available_Sizes_Top__c, Available_Sizes_Pants__c, Available_Sizes_Shoes__c, Shoe_Type__c
            FROM Product2 WHERE IsActive = true AND ProductCode LIKE 'MB-%' ORDER BY Item_MSRP__c DESC
        ];
        for (RecommendationInput input : inputs) {
            RecommendationOutput output = new RecommendationOutput();
            String request = input.customerRequest != null ? input.customerRequest.toLowerCase() : '';
            Integer maxResults = (input.numRecommendations != null && input.numRecommendations > 0) ? Math.min(input.numRecommendations, 6) : 5;
            
            // CRM Preferences lookup
            Preferences__c prefs = null;
            String customerName = null;
            if (String.isNotBlank(input.customerEmail)) {
                List<Contact> contacts = [SELECT Id, FirstName, LastName, (SELECT Id, Preference_Style__c, Preference_Fit__c, Preference_Size_Top__c, Preference_Size_Pants_Dress__c, Preference_Size_Shoes__c, Preference_Type_Shoes__c FROM Preferences__r LIMIT 1) FROM Contact WHERE Email = :input.customerEmail LIMIT 1];
                if (!contacts.isEmpty()) {
                    Contact c = contacts[0];
                    customerName = (c.FirstName != null ? c.FirstName : '') + ' ' + (c.LastName != null ? c.LastName : '');
                    customerName = customerName.trim();
                    if (!c.Preferences__r.isEmpty()) {
                        prefs = c.Preferences__r[0];
                    }
                }
            }
            output.customerName = customerName;
            output.preferencesApplied = (prefs != null);

            String detectedGender = detectGender(request);
            List<String> detectedOccasions = detectAllOccasions(request);
            List<String> detectedStyles = detectAllStyles(request);
            output.detectedGender = detectedGender;
            output.detectedOccasion = detectedOccasions.isEmpty() ? null : String.join(detectedOccasions, ',');
            output.detectedStyle = detectedStyles.isEmpty() ? null : String.join(detectedStyles, ',');
            List<ScoredProduct> scoredProducts = new List<ScoredProduct>();
            for (Product2 p : allProducts) {
                if (String.isNotBlank(input.categoryFilter) && p.Family != input.categoryFilter) continue;
                if (input.maxBudget != null && p.Item_MSRP__c > input.maxBudget) continue;
                if (detectedGender == 'mens' && WOMENS_CATEGORIES.contains(p.Family)) continue;
                if (detectedGender == 'womens' && MENS_CATEGORIES.contains(p.Family)) continue;
                
                Integer score = calculateScore(p, request, detectedOccasions, detectedStyles, detectedGender);
                
                // CRM PREFERENCES BOOST — skip if request is for someone else
                if (prefs != null) {
                    Boolean isForOther = (request.contains('mon mari') || request.contains('my husband') || request.contains('husband') ||
                        request.contains('mon pere') || request.contains('my father') ||
                        request.contains('mon fils') || request.contains('my son') ||
                        request.contains('mon copain') || request.contains('my boyfriend') ||
                        request.contains('for him') || request.contains('pour lui') ||
                        request.contains('mon epouse') || request.contains('my wife') || request.contains('wife') ||
                        request.contains('ma mere') || request.contains('my mother') ||
                        request.contains('for her') || request.contains('pour elle'));
                    if (!isForOther) {
                        score += calculatePreferenceBoost(p, prefs);
                    }
                }
                
                if (score > 0) scoredProducts.add(new ScoredProduct(p, score));
            }
            scoredProducts.sort();
            
            List<Map<String, Object>> recs = new List<Map<String, Object>>();
            for (Integer i = 0; i < Math.min(maxResults, scoredProducts.size()); i++) {
                ScoredProduct sp = scoredProducts[i];
                Map<String, Object> prod = new Map<String, Object>();
                prod.put('id', sp.product.Id);
                prod.put('name', sp.product.Name);
                prod.put('code', sp.product.ProductCode);
                prod.put('category', sp.product.Family);
                prod.put('description', sp.product.Description);
                prod.put('shortDescription', sp.product.Short_Description__c);
                prod.put('imageUrl', sp.product.Image_URL__c);
                prod.put('price', sp.product.Item_MSRP__c);
                prod.put('relevanceScore', sp.score);
                recs.add(prod);
            }
            // Fallback if empty
            if (recs.isEmpty()) {
                for (Product2 p : allProducts) {
                    if (recs.size() >= maxResults) break;
                    if (detectedGender == 'mens' && WOMENS_CATEGORIES.contains(p.Family)) continue;
                    if (detectedGender == 'womens' && MENS_CATEGORIES.contains(p.Family)) continue;
                    if (input.maxBudget != null && p.Item_MSRP__c > input.maxBudget) continue;
                    Map<String, Object> prod = new Map<String, Object>();
                    prod.put('id', p.Id); prod.put('name', p.Name); prod.put('code', p.ProductCode);
                    prod.put('category', p.Family); prod.put('description', p.Description);
                    prod.put('shortDescription', p.Short_Description__c); prod.put('imageUrl', p.Image_URL__c);
                    prod.put('price', p.Item_MSRP__c); prod.put('relevanceScore', 1);
                    recs.add(prod);
                }
            }
            output.recommendedProductsJson = JSON.serialize(recs);
            output.recommendationCount = recs.size();
            output.recommendationSummary = 'Curated ' + recs.size() + ' pieces';
            if (customerName != null) output.recommendationSummary += ' for ' + customerName;
            if (prefs != null) output.recommendationSummary += ' (personalized)';
            if (detectedGender != null) output.recommendationSummary += ' (' + detectedGender + ')';
            if (!detectedOccasions.isEmpty()) output.recommendationSummary += ' for ' + detectedOccasions[0];
            outputs.add(output);
        }
        return outputs;
    }

    // CRM PREFERENCE SCORING
    private static Integer calculatePreferenceBoost(Product2 p, Preferences__c prefs) {
        Integer boost = 0;
        String productStyleKw = p.Style_Keywords__c != null ? p.Style_Keywords__c.toLowerCase() : '';
        // Style keyword matching: +8 per matching keyword
        if (String.isNotBlank(prefs.Preference_Style__c) && String.isNotBlank(productStyleKw)) {
            for (String kw : prefs.Preference_Style__c.toLowerCase().split(',')) {
                kw = kw.trim();
                if (kw.length() > 0 && productStyleKw.contains(kw)) boost += 8;
            }
        }
        // Fit matching: +5
        if (String.isNotBlank(prefs.Preference_Fit__c) && p.Fit__c == prefs.Preference_Fit__c) boost += 5;
        // Shoe type matching: +10
        if (String.isNotBlank(prefs.Preference_Type_Shoes__c) && String.isNotBlank(p.Shoe_Type__c)) {
            for (String st : prefs.Preference_Type_Shoes__c.split(';')) {
                if (st.trim().equalsIgnoreCase(p.Shoe_Type__c)) { boost += 10; break; }
            }
        }
        return boost;
    }

    private static String detectGender(String request) {
        Integer mensScore = 0; Integer womensScore = 0;
        for (String s : STRONG_MENS_SIGNALS) { if (request.contains(s)) mensScore += 10; }
        for (String s : STRONG_WOMENS_SIGNALS) { if (request.contains(s)) womensScore += 10; }
        for (String s : PRODUCT_MENS_SIGNALS) { if (request.contains(s)) mensScore += 8; }
        for (String s : PRODUCT_WOMENS_SIGNALS) { if (request.contains(s)) womensScore += 8; }
        for (String s : WEAK_MENS_SIGNALS) { if (request.contains(s)) mensScore += 3; }
        for (String s : WEAK_WOMENS_SIGNALS) { if (request.contains(s)) womensScore += 3; }
        if (mensScore > womensScore && mensScore >= 3) return 'mens';
        if (womensScore > mensScore && womensScore >= 3) return 'womens';
        return null;
    }

    private static List<String> detectAllOccasions(String request) {
        List<String> matches = new List<String>();
        for (String occasion : OCCASION_KEYWORDS.keySet()) {
            Integer matchCount = 0;
            for (String kw : OCCASION_KEYWORDS.get(occasion)) { if (request.contains(kw)) matchCount++; }
            if (matchCount >= 1) matches.add(occasion);
        }
        return matches;
    }
    
    private static List<String> detectAllStyles(String request) {
        List<String> matches = new List<String>();
        for (String style : STYLE_KEYWORDS.keySet()) {
            Integer matchCount = 0;
            for (String kw : STYLE_KEYWORDS.get(style)) { if (request.contains(kw)) matchCount++; }
            if (matchCount >= 1) matches.add(style);
        }
        return matches;
    }

    private static Integer calculateScore(Product2 p, String request, List<String> occasions, List<String> styles, String gender) {
        Integer score = 0;
        String productText = ((p.Name != null ? p.Name : '') + ' ' + (p.Description != null ? p.Description : '') + ' ' + (p.Short_Description__c != null ? p.Short_Description__c : '')).toLowerCase();
        for (String word : request.split('\\s+')) { if (word.length() > 3 && productText.contains(word)) score += 10; }
        for (String occasion : occasions) { if (OCCASION_KEYWORDS.containsKey(occasion)) { for (String kw : OCCASION_KEYWORDS.get(occasion)) { if (productText.contains(kw)) score += 4; } } }
        for (String style : styles) { if (STYLE_KEYWORDS.containsKey(style)) { for (String kw : STYLE_KEYWORDS.get(style)) { if (productText.contains(kw)) score += 3; } } }
        if (gender == 'mens' && MENS_CATEGORIES.contains(p.Family)) score += 15;
        if (gender == 'womens' && WOMENS_CATEGORIES.contains(p.Family)) score += 15;
        if (gender != null && UNISEX_CATEGORIES.contains(p.Family)) score += 3;
        if ((request.contains('sac') || request.contains('bag') || request.contains('handbag') || request.contains('purse')) && p.Family == 'Bags') score += 10;
        if ((request.contains('chaussure') || request.contains('shoe') || request.contains('boots') || request.contains('sneaker')) && p.Family != null && p.Family.contains('Shoes')) score += 10;
        if ((request.contains('parfum') || request.contains('fragrance') || request.contains('perfume') || request.contains('scent')) && p.Family == 'Fragrances') score += 10;
        if ((request.contains('accessoire') || request.contains('accessor') || request.contains('bijou') || request.contains('jewel') || request.contains('montre') || request.contains('watch')) && p.Family == 'Accessories') score += 10;
        if ((request.contains('maison') || request.contains('home') || request.contains('deco') || request.contains('bougie') || request.contains('candle')) && p.Family == 'Home') score += 10;
        return score;
    }
    
    private class ScoredProduct implements Comparable {
        public Product2 product; public Integer score;
        public ScoredProduct(Product2 p, Integer s) { this.product = p; this.score = s; }
        public Integer compareTo(Object other) { return ((ScoredProduct) other).score - this.score; }
    }
}
