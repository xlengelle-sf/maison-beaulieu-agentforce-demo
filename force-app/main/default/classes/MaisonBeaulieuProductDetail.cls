public with sharing class MaisonBeaulieuProductDetail {

    public class Input {
        @InvocableVariable(label='Product Name' description='The product name (full or partial) the customer wants to view in detail. Fuzzy matching is supported, including accent-insensitive partial matches.' required=true)
        public String productName;
    }

    public class Output {
        @InvocableVariable(label='Success' description='True if the action ran without error, false on no match or exception.')
        public Boolean success;

        @InvocableVariable(label='Product Found' description='True if at least one product matched the request.')
        public Boolean productFound;

        @InvocableVariable(label='Product JSON' description='Structured JSON for the best-matched product, ready for frontend rendering. Fields: id, name, productCode, family, description, shortDescription, imageUrl, price, currency, productUrl, tagline.')
        public String productJson;

        @InvocableVariable(label='Product Url' description='Direct link to the product detail page in Salesforce.')
        public String productUrl;

        @InvocableVariable(label='Tagline' description='Short Maison Beaulieu signature line evoking the product. Useful for the LLM to weave into its narrative.')
        public String tagline;

        @InvocableVariable(label='Status Message' description='Human-readable status — used when no product is found or to confirm what was retrieved.')
        public String statusMessage;
    }

    @InvocableMethod(label='View Maison Beaulieu Product Detail' description='Returns full structured details for a single Maison Beaulieu product (image, price, description, direct Salesforce link, signature tagline). Performs fuzzy and accent-insensitive matching on the product name. Use this whenever the customer asks to see, view, learn more about, or get details on a specific product they have already heard about.')
    public static List<Output> viewProductDetail(List<Input> inputs) {
        List<Output> outputs = new List<Output>();
        for (Input inp : inputs) {
            outputs.add(processOne(inp));
        }
        return outputs;
    }

    private static Output processOne(Input inp) {
        Output o = new Output();
        o.success = false;
        o.productFound = false;

        if (inp == null || String.isBlank(inp.productName)) {
            o.statusMessage = 'No product name provided.';
            return o;
        }

        String raw = inp.productName.trim();
        String normalized = normalize(raw);

        // Two passes: exact-substring on Name, then accent-insensitive token search on Name + ShortDescription
        List<Product2> matches = searchProducts(raw, normalized);

        if (matches.isEmpty()) {
            o.statusMessage = 'No Maison Beaulieu product matches "' + raw + '".';
            o.tagline = 'Maison Beaulieu n\'a pas trouvé cette pièce — souhaitez-vous explorer notre catalogue ?';
            return o;
        }

        Product2 p = matches[0]; // best fuzzy match
        // Frontend deeplink: open the Maison Beaulieu V6 site with the product detail overlay open.
        // Encoding the ProductCode (e.g. MB-WD-001) keeps URLs short, branded, and resilient to internal Salesforce Id changes.
        String FRONTEND_BASE = 'https://YOUR-MAISON-BEAULIEU-APP.herokuapp.com';
        String code = (p.ProductCode != null) ? p.ProductCode : p.Id;
        String productUrl = FRONTEND_BASE + '/?product=' + EncodingUtil.urlEncode(code, 'UTF-8');
        String tagline = composeTagline(p);

        Map<String, Object> jsonMap = new Map<String, Object>();
        jsonMap.put('id', p.Id);
        jsonMap.put('name', p.Name);
        jsonMap.put('productCode', p.ProductCode);
        jsonMap.put('family', p.Family);
        jsonMap.put('description', p.Description);
        jsonMap.put('shortDescription', p.Short_Description__c);
        jsonMap.put('imageUrl', p.Image_URL__c);
        jsonMap.put('price', p.Item_MSRP__c);
        jsonMap.put('currency', 'EUR');
        jsonMap.put('productUrl', productUrl);
        jsonMap.put('tagline', tagline);

        o.success = true;
        o.productFound = true;
        o.productJson = JSON.serialize((Object) jsonMap);
        o.productUrl = productUrl;
        o.tagline = tagline;
        o.statusMessage = 'Found ' + p.Name + ' (' + p.ProductCode + ').';
        return o;
    }

    private static List<Product2> searchProducts(String raw, String normalized) {
        // Pass 1: direct LIKE on Name with raw input (catches case where user typed exactly)
        String like1 = '%' + String.escapeSingleQuotes(raw) + '%';
        List<Product2> r = [
            SELECT Id, Name, ProductCode, Family, Description, Short_Description__c, Image_URL__c, Item_MSRP__c
            FROM Product2
            WHERE IsActive = true
              AND ProductCode LIKE 'MB-%'
              AND Name LIKE :like1
            ORDER BY Name
            LIMIT 5
        ];
        if (!r.isEmpty()) return r;

        // Pass 1b: LIKE on Name with the FULL normalized string (accent-stripped).
        // Critical because product Names in the DB are stored without accents
        // (e.g. "Robe Soiree Etoilee") but customer input often includes accents.
        String like1b = '%' + String.escapeSingleQuotes(normalized) + '%';
        r = [
            SELECT Id, Name, ProductCode, Family, Description, Short_Description__c, Image_URL__c, Item_MSRP__c
            FROM Product2
            WHERE IsActive = true
              AND ProductCode LIKE 'MB-%'
              AND Name LIKE :like1b
            ORDER BY Name
            LIMIT 5
        ];
        if (!r.isEmpty()) return r;

        // Pass 2: token-based — strip accents, search each meaningful token
        List<String> tokens = tokenize(normalized);
        if (tokens.isEmpty()) return r;

        // Build a query that matches Name OR Short_Description__c on any token
        // Apex SOQL doesn't support dynamic LIKE OR easily — use multiple narrow queries
        Set<Id> seen = new Set<Id>();
        List<Product2> out = new List<Product2>();
        for (String tok : tokens) {
            if (tok.length() < 3) continue;
            String like2 = '%' + String.escapeSingleQuotes(tok) + '%';
            List<Product2> r2 = [
                SELECT Id, Name, ProductCode, Family, Description, Short_Description__c, Image_URL__c, Item_MSRP__c
                FROM Product2
                WHERE IsActive = true
                  AND ProductCode LIKE 'MB-%'
                  AND (Name LIKE :like2 OR Short_Description__c LIKE :like2)
                ORDER BY Name
                LIMIT 5
            ];
            for (Product2 p2 : r2) {
                if (!seen.contains(p2.Id)) {
                    seen.add(p2.Id);
                    out.add(p2);
                }
            }
            if (!out.isEmpty()) break; // first matching token is enough for a demo
        }
        return out;
    }

    private static String normalize(String s) {
        if (s == null) return '';
        String x = s.toLowerCase();
        // Strip common French accents
        x = x.replace('à','a').replace('â','a').replace('ä','a')
             .replace('é','e').replace('è','e').replace('ê','e').replace('ë','e')
             .replace('î','i').replace('ï','i')
             .replace('ô','o').replace('ö','o')
             .replace('ù','u').replace('û','u').replace('ü','u')
             .replace('ç','c');
        return x;
    }

    private static List<String> tokenize(String s) {
        // Strip articles + punctuation, split on whitespace
        if (s == null) return new List<String>();
        String x = s.replaceAll('[\\.,;:!\\?\\-\\(\\)]', ' ');
        Set<String> stop = new Set<String>{'the','le','la','les','un','une','des','du','de','d','l','a','of','in','for','please','can','i','view','see','show','me','tell'};
        List<String> out = new List<String>();
        for (String t : x.split('\\s+')) {
            String tt = t.trim();
            if (tt.length() >= 3 && !stop.contains(tt)) {
                out.add(tt);
            }
        }
        return out;
    }

    private static String composeTagline(Product2 p) {
        // Light family-based templating — the LLM will likely re-style this.
        String family = p.Family == null ? '' : p.Family;
        String head;
        if (family == 'Bags') {
            head = 'A Maison Beaulieu signature in fine leather craftsmanship,';
        } else if (family == 'Womens Ready-to-Wear') {
            head = 'A study in Parisian femininity,';
        } else if (family == 'Mens Ready-to-Wear') {
            head = 'A tailored statement of understated luxury,';
        } else if (family == 'Womens Shoes' || family == 'Mens Shoes') {
            head = 'Sculpted craftsmanship, made for unforgettable entrances,';
        } else if (family == 'Accessories') {
            head = 'A finishing detail that defines the silhouette,';
        } else if (family == 'Fragrances') {
            head = 'An olfactory signature whispered in French,';
        } else if (family == 'Home') {
            head = 'A piece of Maison Beaulieu art-de-vivre for the home,';
        } else {
            head = 'A Maison Beaulieu creation,';
        }
        String name = (p.Name == null) ? 'this piece' : p.Name;
        String body = ' ' + name + ' embodies the quiet refinement and timeless elegance of the maison.';
        if (p.Short_Description__c != null && p.Short_Description__c.length() > 0) {
            body += ' ' + p.Short_Description__c.trim() + '.';
        }
        return head + body;
    }
}