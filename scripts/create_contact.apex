// Create or update Contact
List<Contact> existing = [SELECT Id FROM Contact WHERE Email = 'test.customer@example.com' LIMIT 1];
Contact c;
if (existing.isEmpty()) {
    c = new Contact(
        FirstName = 'Caroline',
        LastName = 'Lengelle',
        Email = 'test.customer@example.com',
        Phone = '0600000000',
        Title = 'Art Director',
        MailingCity = 'Paris',
        MailingCountry = 'France'
    );
    insert c;
    System.debug('Created Contact: ' + c.Id);
} else {
    c = existing[0];
    c.FirstName = 'Caroline';
    c.LastName = 'Lengelle';
    c.Phone = '0600000000';
    c.Title = 'Art Director';
    c.MailingCity = 'Paris';
    c.MailingCountry = 'France';
    update c;
    System.debug('Updated Contact: ' + c.Id);
}

// Create or update Preferences
List<Preferences__c> existingPrefs = [SELECT Id FROM Preferences__c WHERE Contact__c = :c.Id LIMIT 1];
Preferences__c pref;
if (existingPrefs.isEmpty()) {
    pref = new Preferences__c(Contact__c = c.Id);
} else {
    pref = existingPrefs[0];
}
pref.Preference_Style__c = 'chic,decontracte,elegant,raffine,feminin,romantique,sophistique,parisien';
pref.Preference_Fit__c = 'ajuste';
pref.Preference_Size_Top__c = 'S';
pref.Preference_Size_Pants_Dress__c = '36';
pref.Preference_Size_Shoes__c = '7';
pref.Preference_Type_Shoes__c = 'escarpin;ballerine;bottine';
upsert pref;
System.debug('Preferences set: ' + pref.Id);
System.debug('ALL DONE - Caroline Martin created with preferences');
