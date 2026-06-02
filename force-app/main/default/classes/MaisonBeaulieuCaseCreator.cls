public class MaisonBeaulieuCaseCreator {
    
    public class CaseInput {
        @InvocableVariable(required=true) public String customerEmail;
        @InvocableVariable(required=true) public String subject;
        @InvocableVariable(required=true) public String description;
        @InvocableVariable public String productName;
        @InvocableVariable public String orderReference;
        @InvocableVariable public String preferredResolution;
        @InvocableVariable public String priority; // Low, Medium, High
    }
    
    public class CaseOutput {
        @InvocableVariable public String caseNumber;
        @InvocableVariable public String caseId;
        @InvocableVariable public Boolean emailSent;
        @InvocableVariable public String errorMessage;
    }
    
    @InvocableMethod(label='Create Maison Beaulieu Case' description='Creates a Case and sends confirmation email')
    public static List<CaseOutput> createCase(List<CaseInput> inputs) {
        List<CaseOutput> results = new List<CaseOutput>();
        for (CaseInput inp : inputs) {
            results.add(processCase(inp));
        }
        return results;
    }
    
    private static CaseOutput processCase(CaseInput inp) {
        CaseOutput out = new CaseOutput();
        out.emailSent = false;
        
        try {
            // 1. Find or create Contact by email
            Contact cont;
            List<Contact> existing = [SELECT Id, FirstName, LastName, Email FROM Contact WHERE Email = :inp.customerEmail LIMIT 1];
            if (!existing.isEmpty()) {
                cont = existing[0];
            } else {
                cont = new Contact(
                    LastName = inp.customerEmail.substringBefore('@'),
                    Email = inp.customerEmail
                );
                insert cont;
            }
            
            // 2. Build Case description
            String fullDesc = inp.description;
            if (String.isNotBlank(inp.productName)) {
                fullDesc += '\n\nProduct: ' + inp.productName;
            }
            if (String.isNotBlank(inp.orderReference)) {
                fullDesc += '\nOrder Reference: ' + inp.orderReference;
            }
            if (String.isNotBlank(inp.preferredResolution)) {
                fullDesc += '\nPreferred Resolution: ' + inp.preferredResolution;
            }
            
            // 3. Create Case
            Case c = new Case(
                ContactId = cont.Id,
                Subject = inp.subject,
                Description = fullDesc,
                Origin = 'Web - Personal Shopper',
                Status = 'New',
                Priority = String.isNotBlank(inp.priority) ? inp.priority : 'Medium'
            );
            insert c;
            
            // Re-query to get CaseNumber
            c = [SELECT Id, CaseNumber FROM Case WHERE Id = :c.Id];
            out.caseId = c.Id;
            out.caseNumber = c.CaseNumber;
            
            // 4. Send confirmation email
            try {
                Messaging.SingleEmailMessage mail = new Messaging.SingleEmailMessage();
                mail.setToAddresses(new String[]{ inp.customerEmail });
                mail.setSubject('Maison Beaulieu — Your request has been registered [Case #' + c.CaseNumber + ']');
                
                String contactName = (cont.FirstName != null ? cont.FirstName : 'Valued Client');
                String body = 'Dear ' + contactName + ',\n\n'
                    + 'Thank you for reaching out to Maison Beaulieu.\n\n'
                    + 'We have registered your request under Case #' + c.CaseNumber + '.\n\n'
                    + 'Summary of your request:\n'
                    + '— ' + inp.subject + '\n\n'
                    + 'Our Customer Care team will review your case and get back to you shortly. '
                    + 'We are committed to ensuring your complete satisfaction.\n\n'
                    + 'With warm regards,\n'
                    + 'Maison Beaulieu Customer Care\n'
                    + 'Paris — New York — Milano';
                
                mail.setPlainTextBody(body);
                mail.setSenderDisplayName('Maison Beaulieu');
                Messaging.sendEmail(new Messaging.SingleEmailMessage[]{ mail });
                out.emailSent = true;
            } catch (Exception emailEx) {
                System.debug('Email send failed: ' + emailEx.getMessage());
                out.emailSent = false;
            }
            
        } catch (Exception ex) {
            out.errorMessage = ex.getMessage();
        }
        
        return out;
    }
}
