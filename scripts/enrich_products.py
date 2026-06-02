import json, os, sys, urllib.request, urllib.parse

# Credentials are read from environment variables (see ../.env.example and ../SETUP.md).
INSTANCE = os.environ.get("SF_INSTANCE_URL", "")
CLIENT_ID = os.environ.get("SF_CONSUMER_KEY", "")
CLIENT_SECRET = os.environ.get("SF_CONSUMER_SECRET", "")
if not (INSTANCE and CLIENT_ID and CLIENT_SECRET):
    sys.exit("Missing SF_INSTANCE_URL / SF_CONSUMER_KEY / SF_CONSUMER_SECRET in environment. See SETUP.md.")

def get_token():
    data = urllib.parse.urlencode({"grant_type":"client_credentials","client_id":CLIENT_ID,"client_secret":CLIENT_SECRET}).encode()
    req = urllib.request.Request(f"{INSTANCE}/services/oauth2/token", data=data, headers={"Content-Type":"application/x-www-form-urlencoded"})
    return json.loads(urllib.request.urlopen(req).read())["access_token"]

def sf_patch(token, rid, fields):
    data = json.dumps(fields).encode()
    req = urllib.request.Request(f"{INSTANCE}/services/data/v62.0/sobjects/Product2/{rid}", data=data, method="PATCH",
                                headers={"Authorization":f"Bearer {token}","Content-Type":"application/json"})
    try: urllib.request.urlopen(req); return True
    except Exception as e: print(f"  ERR {rid}: {e}"); return False

E = {
    "MB-WD-001":{"Style_Keywords__c":"elegant,sophistique,raffine,glamour,romantique,chic","Fit__c":"ajuste","Available_Sizes_Top__c":"XS,S,M,L","Available_Sizes_Pants__c":"34,36,38,40,42"},
    "MB-WD-002":{"Style_Keywords__c":"romantique,boheme,decontracte,floral,feminin,doux","Fit__c":"ample","Available_Sizes_Top__c":"XS,S,M,L,XL","Available_Sizes_Pants__c":"34,36,38,40,42"},
    "MB-WD-003":{"Style_Keywords__c":"classique,elegant,sophistique,chic,intemporel,raffine","Fit__c":"droit","Available_Sizes_Top__c":"XS,S,M,L,XL","Available_Sizes_Pants__c":"34,36,38,40,42,44"},
    "MB-WD-004":{"Style_Keywords__c":"decontracte,chic,boheme,estival,leger,naturel","Fit__c":"droit","Available_Sizes_Top__c":"XS,S,M,L","Available_Sizes_Pants__c":"34,36,38,40"},
    "MB-WD-005":{"Style_Keywords__c":"classique,minimaliste,elegant,raffine,sobre,chic","Fit__c":"droit","Available_Sizes_Top__c":"XS,S,M,L,XL","Available_Sizes_Pants__c":"34,36,38,40,42,44"},
    "MB-WD-006":{"Style_Keywords__c":"romantique,delicat,feminin,doux,leger,chic","Fit__c":"ajuste","Available_Sizes_Top__c":"XS,S,M,L"},
    "MB-WD-007":{"Style_Keywords__c":"classique,intemporel,chic,elegant,sophistique,urbain","Fit__c":"droit","Available_Sizes_Top__c":"XS,S,M,L,XL","Available_Sizes_Pants__c":"34,36,38,40,42"},
    "MB-WD-008":{"Style_Keywords__c":"romantique,elegant,feminin,fluide,raffine,glamour","Fit__c":"ample","Available_Sizes_Top__c":"XS,S,M,L","Available_Sizes_Pants__c":"34,36,38,40,42"},
    "MB-WD-009":{"Style_Keywords__c":"decontracte,confort,doux,cocooning,naturel,chic","Fit__c":"confort","Available_Sizes_Top__c":"XS,S,M,L,XL"},
    "MB-WD-010":{"Style_Keywords__c":"audacieux,chic,moderne,elegant,sophistique,urbain","Fit__c":"ajuste","Available_Sizes_Top__c":"XS,S,M,L","Available_Sizes_Pants__c":"34,36,38,40"},
    "MB-WD-011":{"Style_Keywords__c":"romantique,boheme,delicat,feminin,artistique,leger","Fit__c":"ample","Available_Sizes_Top__c":"XS,S,M,L,XL"},
    "MB-WD-012":{"Style_Keywords__c":"chic,sophistique,noir,elegant,parisien,glamour","Fit__c":"ajuste","Available_Sizes_Top__c":"XS,S,M,L","Available_Sizes_Pants__c":"34,36,38,40"},
    "MB-WD-013":{"Style_Keywords__c":"audacieux,elegant,dramatique,sophistique,statement,raffine","Fit__c":"ample","Available_Sizes_Top__c":"S,M,L,XL"},
    "MB-WD-014":{"Style_Keywords__c":"classique,raffine,chic,feminin,elegant,sobre","Fit__c":"ajuste","Available_Sizes_Top__c":"XS,S,M,L"},
    "MB-MM-001":{"Style_Keywords__c":"classique,chic,elegant,sophistique,intemporel,raffine","Fit__c":"ajuste","Available_Sizes_Top__c":"S,M,L,XL","Available_Sizes_Pants__c":"38,40,42,44,46,48"},
    "MB-MM-002":{"Style_Keywords__c":"elegant,classique,sophistique,formel,raffine,chic","Fit__c":"ajuste","Available_Sizes_Top__c":"S,M,L,XL","Available_Sizes_Pants__c":"38,40,42,44,46,48,50"},
    "MB-MM-003":{"Style_Keywords__c":"classique,raffine,sobre,elegant,chic,minimaliste","Fit__c":"ajuste","Available_Sizes_Top__c":"S,M,L,XL"},
    "MB-MM-004":{"Style_Keywords__c":"decontracte,marin,naturel,confort,casual,frais","Fit__c":"confort","Available_Sizes_Top__c":"S,M,L,XL"},
    "MB-MM-005":{"Style_Keywords__c":"decontracte,sportif,chic,casual,elegant,frais","Fit__c":"droit","Available_Sizes_Top__c":"S,M,L,XL"},
    "MB-MM-006":{"Style_Keywords__c":"decontracte,estival,leger,casual,confort,vacances","Fit__c":"confort","Available_Sizes_Top__c":"S,M,L,XL","Available_Sizes_Pants__c":"38,40,42,44"},
    "MB-MM-007":{"Style_Keywords__c":"classique,elegant,sophistique,chic,intemporel,hiver","Fit__c":"droit","Available_Sizes_Top__c":"S,M,L,XL"},
    "MB-MM-008":{"Style_Keywords__c":"classique,raffine,chic,elegant,sobre,layering","Fit__c":"ajuste","Available_Sizes_Top__c":"S,M,L,XL"},
    "MB-MM-009":{"Style_Keywords__c":"decontracte,casual,confort,chic,moderne,urbain","Fit__c":"droit","Available_Sizes_Pants__c":"38,40,42,44,46"},
    "MB-MM-010":{"Style_Keywords__c":"aventurier,decontracte,boheme,estival,naturel,safari","Fit__c":"droit","Available_Sizes_Top__c":"S,M,L,XL"},
    "MB-MM-011":{"Style_Keywords__c":"minimaliste,decontracte,casual,sobre,basique,moderne","Fit__c":"droit","Available_Sizes_Top__c":"S,M,L,XL"},
    "MB-MM-012":{"Style_Keywords__c":"audacieux,artistique,boheme,chic,original,soiree","Fit__c":"ajuste","Available_Sizes_Top__c":"S,M,L,XL"},
    "MB-MM-013":{"Style_Keywords__c":"classique,elegant,sophistique,chic,intemporel,luxueux","Fit__c":"droit","Available_Sizes_Top__c":"S,M,L,XL"},
    "MB-MM-014":{"Style_Keywords__c":"decontracte,estival,naturel,leger,provence,casual","Fit__c":"confort","Available_Sizes_Top__c":"S,M,L,XL"},
    "MB-MM-015":{"Style_Keywords__c":"decontracte,confort,doux,cocooning,classique,casual","Fit__c":"confort","Available_Sizes_Top__c":"S,M,L,XL"},
    "MB-WS-001":{"Style_Keywords__c":"elegant,classique,chic,raffine,feminin,intemporel","Shoe_Type__c":"escarpin","Available_Sizes_Shoes__c":"5,5.5,6,6.5,7,7.5,8,8.5,9"},
    "MB-WS-002":{"Style_Keywords__c":"estival,decontracte,boheme,leger,vacances,romantique","Shoe_Type__c":"sandale","Available_Sizes_Shoes__c":"5,5.5,6,6.5,7,7.5,8,8.5,9"},
    "MB-WS-003":{"Style_Keywords__c":"audacieux,chic,urbain,moderne,elegant,parisien","Shoe_Type__c":"bottine","Available_Sizes_Shoes__c":"5,5.5,6,6.5,7,7.5,8,8.5,9"},
    "MB-WS-004":{"Style_Keywords__c":"decontracte,chic,elegant,feminin,confort,raffine","Shoe_Type__c":"mule","Available_Sizes_Shoes__c":"5,5.5,6,6.5,7,7.5,8,8.5,9"},
    "MB-WS-005":{"Style_Keywords__c":"classique,delicat,feminin,confort,elegant,minimaliste","Shoe_Type__c":"ballerine","Available_Sizes_Shoes__c":"5,5.5,6,6.5,7,7.5,8,8.5,9"},
    "MB-WS-006":{"Style_Keywords__c":"decontracte,estival,boheme,vacances,leger,naturel","Shoe_Type__c":"sandale","Available_Sizes_Shoes__c":"5,5.5,6,6.5,7,7.5,8,8.5,9"},
    "MB-WS-007":{"Style_Keywords__c":"classique,chic,confort,elegant,raffine,moderne","Shoe_Type__c":"mocassin","Available_Sizes_Shoes__c":"5,5.5,6,6.5,7,7.5,8,8.5,9"},
    "MB-MS-001":{"Style_Keywords__c":"classique,elegant,raffine,chic,intemporel,sophistique","Shoe_Type__c":"mocassin","Available_Sizes_Shoes__c":"7,7.5,8,8.5,9,9.5,10,10.5,11,11.5,12"},
    "MB-MS-002":{"Style_Keywords__c":"classique,formel,elegant,raffine,sophistique,chic","Shoe_Type__c":"derby","Available_Sizes_Shoes__c":"7,7.5,8,8.5,9,9.5,10,10.5,11,11.5,12"},
    "MB-MS-003":{"Style_Keywords__c":"decontracte,moderne,urbain,casual,sportif,minimaliste","Shoe_Type__c":"sneaker","Available_Sizes_Shoes__c":"7,7.5,8,8.5,9,9.5,10,10.5,11,11.5,12"},
    "MB-MS-004":{"Style_Keywords__c":"audacieux,urbain,moderne,chic,elegant,rock","Shoe_Type__c":"botte","Available_Sizes_Shoes__c":"7,7.5,8,8.5,9,9.5,10,10.5,11,11.5,12"},
    "MB-MS-005":{"Style_Keywords__c":"classique,formel,elegant,raffine,intemporel,chic","Shoe_Type__c":"oxford","Available_Sizes_Shoes__c":"7,7.5,8,8.5,9,9.5,10,10.5,11,11.5,12"},
    "MB-MS-006":{"Style_Keywords__c":"decontracte,estival,leger,vacances,casual,mediterranean","Shoe_Type__c":"sandale","Available_Sizes_Shoes__c":"7,7.5,8,8.5,9,9.5,10,10.5,11,11.5,12"},
    "MB-BA-001":{"Style_Keywords__c":"classique,elegant,chic,sophistique,intemporel,raffine"},
    "MB-BA-002":{"Style_Keywords__c":"elegant,chic,soiree,glamour,raffine,sophistique"},
    "MB-BA-003":{"Style_Keywords__c":"decontracte,voyage,casual,confort,aventurier,pratique"},
    "MB-BA-004":{"Style_Keywords__c":"chic,feminin,delicat,elegant,romantique,moderne"},
    "MB-BA-005":{"Style_Keywords__c":"decontracte,casual,minimaliste,moderne,urbain,pratique"},
    "MB-BA-006":{"Style_Keywords__c":"decontracte,casual,pratique,moderne,urbain,chic"},
    "MB-BA-007":{"Style_Keywords__c":"boheme,decontracte,artistique,casual,naturel,vintage"},
    "MB-BA-008":{"Style_Keywords__c":"classique,formel,professionnel,elegant,sophistique,masculin"},
    "MB-BA-009":{"Style_Keywords__c":"glamour,elegant,soiree,chic,audacieux,statement"},
    "MB-BA-010":{"Style_Keywords__c":"decontracte,moderne,casual,boheme,urbain,tendance"},
    "MB-AC-001":{"Style_Keywords__c":"classique,elegant,confort,chic,doux,intemporel"},
    "MB-AC-002":{"Style_Keywords__c":"chic,estival,moderne,decontracte,glamour,vacances"},
    "MB-AC-003":{"Style_Keywords__c":"classique,formel,elegant,raffine,sophistique,chic"},
    "MB-AC-004":{"Style_Keywords__c":"classique,minimaliste,elegant,sobre,raffine,masculin"},
    "MB-AC-005":{"Style_Keywords__c":"classique,elegant,intemporel,sophistique,luxueux,raffine"},
    "MB-AC-006":{"Style_Keywords__c":"classique,elegant,sobre,minimaliste,chic,raffine"},
    "MB-AC-007":{"Style_Keywords__c":"elegant,romantique,feminin,raffine,glamour,statement"},
    "MB-AC-008":{"Style_Keywords__c":"decontracte,estival,chic,classique,vacances,elegant"},
    "MB-AC-009":{"Style_Keywords__c":"boheme,artistique,colore,romantique,feminin,chic"},
    "MB-AC-010":{"Style_Keywords__c":"elegant,glamour,sophistique,soiree,classique,dramatique"},
    "MB-AC-011":{"Style_Keywords__c":"classique,formel,elegant,masculin,raffine,luxueux"},
    "MB-AC-012":{"Style_Keywords__c":"moderne,minimaliste,tendance,chic,urbain,pratique"},
    "MB-AC-013":{"Style_Keywords__c":"voyage,aventurier,pratique,elegant,classique,luxueux"},
    "MB-AC-014":{"Style_Keywords__c":"classique,elegant,formel,chic,sophistique,dandysme"},
    "MB-AC-015":{"Style_Keywords__c":"elegant,raffine,feminin,romantique,intemporel,chic"},
    "MB-PF-001":{"Style_Keywords__c":"mysterieux,elegant,nocturne,sophistique,sensuel,audacieux"},
    "MB-PF-002":{"Style_Keywords__c":"delicat,frais,romantique,doux,feminin,lumineux"},
    "MB-PF-003":{"Style_Keywords__c":"masculin,audacieux,boise,chaud,profond,sophistique"},
    "MB-PF-004":{"Style_Keywords__c":"romantique,feminin,classique,elegant,doux,raffine"},
    "MB-HM-001":{"Style_Keywords__c":"elegant,classique,luxueux,chaleureux,raffine,cocooning"},
    "MB-HM-002":{"Style_Keywords__c":"confort,chaleureux,classique,cocooning,naturel,doux"},
    "MB-HM-003":{"Style_Keywords__c":"confort,luxueux,decontracte,doux,spa,cocooning"},
    "MB-HM-004":{"Style_Keywords__c":"classique,elegant,raffine,minimaliste,chic,artistique"},
    "MB-HM-005":{"Style_Keywords__c":"classique,elegant,raffine,decoratif,chic,intemporel"},
    "MB-HM-006":{"Style_Keywords__c":"romantique,delicat,feminin,floral,doux,elegant"},
}

token = get_token()
print("Token acquired")
url = f"{INSTANCE}/services/data/v62.0/query?q=" + urllib.parse.quote("SELECT Id, ProductCode FROM Product2 WHERE IsActive=true AND ProductCode LIKE 'MB-%'")
req = urllib.request.Request(url, headers={"Authorization":f"Bearer {token}"})
products = json.loads(urllib.request.urlopen(req).read())["records"]
code_to_id = {p["ProductCode"]: p["Id"] for p in products}
print(f"Found {len(code_to_id)} products")
ok = fail = 0
for code, fields in E.items():
    pid = code_to_id.get(code)
    if not pid: continue
    if sf_patch(token, pid, fields): ok += 1
    else: fail += 1
print(f"Done: {ok} updated, {fail} failed")
