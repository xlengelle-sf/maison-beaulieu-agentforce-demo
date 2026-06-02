PermissionSet ps;
List<PermissionSet> existing = [SELECT Id FROM PermissionSet WHERE Name = 'MaisonBeaulieu_ProductFields' LIMIT 1];
if (existing.isEmpty()) {
    ps = new PermissionSet(Name = 'MaisonBeaulieu_ProductFields', Label = 'Maison Beaulieu Product Fields');
    insert ps;
    System.debug('Created PermissionSet: ' + ps.Id);
} else {
    ps = existing[0];
    System.debug('Using existing PermissionSet: ' + ps.Id);
}

List<String> fieldNames = new List<String>{
    'Product2.Style_Keywords__c', 'Product2.Fit__c', 'Product2.Available_Sizes_Top__c',
    'Product2.Available_Sizes_Pants__c', 'Product2.Available_Sizes_Shoes__c', 'Product2.Shoe_Type__c'
};

List<FieldPermissions> fpList = new List<FieldPermissions>();
Set<String> existingFPs = new Set<String>();
for (FieldPermissions fp : [SELECT Field FROM FieldPermissions WHERE ParentId = :ps.Id AND SobjectType = 'Product2']) {
    existingFPs.add(fp.Field);
}
for (String fn : fieldNames) {
    if (!existingFPs.contains(fn)) {
        fpList.add(new FieldPermissions(ParentId = ps.Id, SobjectType = 'Product2', Field = fn, PermissionsRead = true, PermissionsEdit = true));
    }
}
if (!fpList.isEmpty()) {
    insert fpList;
    System.debug('Inserted ' + fpList.size() + ' Product2 field permissions');
}

List<String> prefFields = new List<String>{
    'Preferences__c.Contact__c', 'Preferences__c.Preference_Style__c', 'Preferences__c.Preference_Fit__c',
    'Preferences__c.Preference_Size_Top__c', 'Preferences__c.Preference_Size_Pants_Dress__c',
    'Preferences__c.Preference_Size_Shoes__c', 'Preferences__c.Preference_Type_Shoes__c'
};
List<FieldPermissions> prefFPList = new List<FieldPermissions>();
Set<String> existingPrefFPs = new Set<String>();
for (FieldPermissions fp : [SELECT Field FROM FieldPermissions WHERE ParentId = :ps.Id AND SobjectType = 'Preferences__c']) {
    existingPrefFPs.add(fp.Field);
}
for (String fn : prefFields) {
    if (!existingPrefFPs.contains(fn)) {
        prefFPList.add(new FieldPermissions(ParentId = ps.Id, SobjectType = 'Preferences__c', Field = fn, PermissionsRead = true, PermissionsEdit = true));
    }
}
if (!prefFPList.isEmpty()) {
    insert prefFPList;
    System.debug('Inserted ' + prefFPList.size() + ' Preferences field permissions');
}

List<ObjectPermissions> existingOPs = [SELECT Id FROM ObjectPermissions WHERE ParentId = :ps.Id AND SobjectType = 'Preferences__c'];
if (existingOPs.isEmpty()) {
    insert new ObjectPermissions(ParentId = ps.Id, SobjectType = 'Preferences__c', PermissionsCreate = true, PermissionsRead = true, PermissionsEdit = true, PermissionsDelete = true);
    System.debug('Added Preferences__c object permission');
}

User integrationUser = [SELECT Id FROM User WHERE Username = 'your-org-user@example.com' LIMIT 1];
List<PermissionSetAssignment> existingAssign = [SELECT Id FROM PermissionSetAssignment WHERE AssigneeId = :integrationUser.Id AND PermissionSetId = :ps.Id LIMIT 1];
if (existingAssign.isEmpty()) {
    insert new PermissionSetAssignment(AssigneeId = integrationUser.Id, PermissionSetId = ps.Id);
    System.debug('Assigned PermSet to user');
}
System.debug('ALL DONE');
