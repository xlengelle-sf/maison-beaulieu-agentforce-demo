// Update Caroline's preferences with expanded style vocabulary
List<Contact> contacts = [SELECT Id FROM Contact WHERE Email = 'test.customer@example.com' LIMIT 1];
if (!contacts.isEmpty()) {
    List<Preferences__c> prefs = [SELECT Id FROM Preferences__c WHERE Contact__c = :contacts[0].Id LIMIT 1];
    if (!prefs.isEmpty()) {
        prefs[0].Preference_Style__c = 'chic,decontracte,elegant,raffine,feminin,romantique,sophistique,parisien,boheme,champetre,floral,artisanal,casual-chic,naturel,printanier';
        update prefs[0];
        System.debug('Updated Caroline preferences: ' + prefs[0].Preference_Style__c);
    }
}
