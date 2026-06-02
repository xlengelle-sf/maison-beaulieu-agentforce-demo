public with sharing class MaisonBeaulieuProductCompare {

    public class CompareInput {
        @InvocableVariable(label='Product 1 Name' description='Name or partial name of first product' required=true)
        public String product1Name;
        @InvocableVariable(label='Product 2 Name' description='Name or partial name of second product' required=true)
        public String product2Name;
    }

    public class CompareOutput {
        @InvocableVariable(label='Comparison JSON')
        public String comparisonJson;
        @InvocableVariable(label='Product 1 Found')
        public Boolean product1Found;
        @InvocableVariable(label='Product 2 Found')
        public Boolean product2Found;
    }

    @InvocableMethod(label='Compare Maison Beaulieu Products' description='Retrieves detailed info for two products by name for comparison.')
    public static List<CompareOutput> compareProducts(List<CompareInput> inputs) {
        List<CompareOutput> outputs = new List<CompareOutput>();

        List<Product2> allProducts = [
            SELECT Id, Name, ProductCode, Family, Description, Short_Description__c,
                   Image_URL__c, Item_MSRP__c
            FROM Product2
            WHERE IsActive = true AND ProductCode LIKE 'MB-%'
        ];

        for (CompareInput input : inputs) {
            CompareOutput output = new CompareOutput();
            String name1 = input.product1Name != null ? input.product1Name.toLowerCase().trim() : '';
            String name2 = input.product2Name != null ? input.product2Name.toLowerCase().trim() : '';

            Product2 p1 = findBestMatch(allProducts, name1);
            Product2 p2 = findBestMatch(allProducts, name2);

            output.product1Found = (p1 != null);
            output.product2Found = (p2 != null);

            Map<String, Object> result = new Map<String, Object>();
            if (p1 != null) result.put('product1', serializeProduct(p1));
            if (p2 != null) result.put('product2', serializeProduct(p2));

            output.comparisonJson = JSON.serialize(result);
            outputs.add(output);
        }
        return outputs;
    }

    private static Product2 findBestMatch(List<Product2> products, String searchName) {
        if (String.isBlank(searchName)) return null;

        // Exact match first
        for (Product2 p : products) {
            if (p.Name != null && p.Name.toLowerCase() == searchName) return p;
        }
        // Contains match
        for (Product2 p : products) {
            if (p.Name != null && p.Name.toLowerCase().contains(searchName)) return p;
        }
        // Reverse contains (search term contains product name)
        for (Product2 p : products) {
            if (p.Name != null && searchName.contains(p.Name.toLowerCase())) return p;
        }
        // Token overlap scoring
        List<String> searchTokens = searchName.split('\\s+');
        Product2 bestMatch = null;
        Integer bestScore = 0;
        for (Product2 p : products) {
            if (p.Name == null) continue;
            String pLower = p.Name.toLowerCase();
            Integer score = 0;
            for (String token : searchTokens) {
                if (token.length() > 2 && pLower.contains(token)) score++;
            }
            if (score > bestScore) {
                bestScore = score;
                bestMatch = p;
            }
        }
        return bestScore > 0 ? bestMatch : null;
    }

    private static Map<String, Object> serializeProduct(Product2 p) {
        Map<String, Object> m = new Map<String, Object>();
        m.put('id', p.Id);
        m.put('name', p.Name);
        m.put('code', p.ProductCode);
        m.put('category', p.Family);
        m.put('description', p.Description);
        m.put('shortDescription', p.Short_Description__c);
        m.put('imageUrl', p.Image_URL__c);
        m.put('price', p.Item_MSRP__c);
        return m;
    }
}
