#!/usr/bin/env python3
"""Create 50 new casual-chic products + fix existing bad images for Maison Beaulieu"""
import json, os, sys, urllib.request, urllib.parse, time

# Credentials are read from environment variables (see ../.env.example and ../SETUP.md).
# Load them however you like, e.g.:  set -a; source ../.env; set +a; python3 create_50_products.py
INSTANCE = os.environ.get("SF_INSTANCE_URL", "")
CLIENT_ID = os.environ.get("SF_CONSUMER_KEY", "")
CLIENT_SECRET = os.environ.get("SF_CONSUMER_SECRET", "")
if not (INSTANCE and CLIENT_ID and CLIENT_SECRET):
    sys.exit("Missing SF_INSTANCE_URL / SF_CONSUMER_KEY / SF_CONSUMER_SECRET in environment. See SETUP.md.")

def get_token():
    data = urllib.parse.urlencode({"grant_type":"client_credentials","client_id":CLIENT_ID,"client_secret":CLIENT_SECRET}).encode()
    req = urllib.request.Request(f"{INSTANCE}/services/oauth2/token", data=data, headers={"Content-Type":"application/x-www-form-urlencoded"})
    return json.loads(urllib.request.urlopen(req).read())["access_token"]

def sf_patch(token, sobject, rid, fields):
    data = json.dumps(fields).encode()
    req = urllib.request.Request(f"{INSTANCE}/services/data/v62.0/sobjects/{sobject}/{rid}", data=data, method="PATCH",
                                headers={"Authorization":f"Bearer {token}","Content-Type":"application/json"})
    try: urllib.request.urlopen(req); return True
    except Exception as e: print(f"  PATCH ERR: {e}"); return False

def sf_create(token, sobject, fields):
    data = json.dumps(fields).encode()
    req = urllib.request.Request(f"{INSTANCE}/services/data/v62.0/sobjects/{sobject}/", data=data, method="POST",
                                headers={"Authorization":f"Bearer {token}","Content-Type":"application/json"})
    try:
        resp = urllib.request.urlopen(req)
        result = json.loads(resp.read())
        return result.get("id")
    except urllib.error.HTTPError as e:
        body = e.read().decode()
        print(f"  CREATE ERR: {body[:200]}")
        return None


# ============================================================
# STEP 1: Fix existing bad images
# ============================================================
IMAGE_FIXES = {
    # Bottines Pigalle: was hiking boots, replace with elegant ankle boots
    "MB-WS-003": "https://images.unsplash.com/photo-1543163521-1bf539c55dd2?w=800&q=80",
}

# ============================================================
# STEP 2: 50 new products - Casual Chic / Sessun / Sezane / Balzac style
# ============================================================
NEW_PRODUCTS = [
    # --- WOMENS READY-TO-WEAR: Dresses ---
    {"ProductCode":"MB-WD-015","Name":"Robe Lin Luberon","Family":"Womens Ready-to-Wear","Description":"Midi dress in washed natural linen with gathered waist and mother-of-pearl buttons. Effortless Provencal elegance.","Short_Description__c":"Robe midi lin naturel taille froncee","Item_MSRP__c":420,"Image_URL__c":"https://images.unsplash.com/photo-1515886657613-9f3515b0c78f?w=800&q=80","Style_Keywords__c":"decontracte,champetre,naturel,lin,campagne,estival,boheme,leger","Fit__c":"ample","Available_Sizes_Top__c":"XS,S,M,L,XL","Available_Sizes_Pants__c":"34,36,38,40,42"},
    {"ProductCode":"MB-WD-016","Name":"Robe Fleurie Giverny","Family":"Womens Ready-to-Wear","Description":"Flowing midi dress in Liberty floral print on ecru cotton voile. Romantic garden party silhouette with smocked bodice.","Short_Description__c":"Robe midi imprime floral coton voile","Item_MSRP__c":480,"Image_URL__c":"https://images.unsplash.com/photo-1572804013309-59a88b7e92f1?w=800&q=80","Style_Keywords__c":"romantique,floral,champetre,imprime,boheme,campagne,feminin,printanier,liberty","Fit__c":"ample","Available_Sizes_Top__c":"XS,S,M,L","Available_Sizes_Pants__c":"34,36,38,40"},
    {"ProductCode":"MB-WD-017","Name":"Robe Portefeuille Bastille","Family":"Womens Ready-to-Wear","Description":"Wrap dress in fluid crepe de chine with delicate polka dots. Adjustable tie waist flatters every silhouette.","Short_Description__c":"Robe portefeuille crepe a pois","Item_MSRP__c":520,"Image_URL__c":"https://images.unsplash.com/photo-1612336307429-8a898d10e223?w=800&q=80","Style_Keywords__c":"chic,feminin,elegant,decontracte,parisien,pois,raffine,moderne","Fit__c":"ajuste","Available_Sizes_Top__c":"XS,S,M,L","Available_Sizes_Pants__c":"34,36,38,40"},
    {"ProductCode":"MB-WD-018","Name":"Robe Sauge Provence","Family":"Womens Ready-to-Wear","Description":"A-line dress in sage green linen-cotton blend with patch pockets and wooden buttons. Countryside charm meets city style.","Short_Description__c":"Robe evasee lin sauge poches plaquees","Item_MSRP__c":380,"Image_URL__c":"https://images.unsplash.com/photo-1496747611176-843222e1e57c?w=800&q=80","Style_Keywords__c":"champetre,naturel,sauge,campagne,decontracte,ecologique,artisanal,bucolique","Fit__c":"droit","Available_Sizes_Top__c":"XS,S,M,L,XL","Available_Sizes_Pants__c":"34,36,38,40,42"},
    {"ProductCode":"MB-WD-019","Name":"Robe Brodee Collioure","Family":"Womens Ready-to-Wear","Description":"Off-white cotton dress with hand-style embroidery at neckline and hem. Perfect for Mediterranean mornings.","Short_Description__c":"Robe coton ecru broderie artisanale","Item_MSRP__c":550,"Image_URL__c":"https://images.unsplash.com/photo-1562572159-4efc207f5aff?w=800&q=80","Style_Keywords__c":"broderie,artisanal,boheme,ecru,folk,romantique,estival,mediterranean","Fit__c":"ample","Available_Sizes_Top__c":"XS,S,M,L","Available_Sizes_Pants__c":"34,36,38,40"},
    {"ProductCode":"MB-WD-020","Name":"Robe Rayee Bord de Mer","Family":"Womens Ready-to-Wear","Description":"Striped mariniere-style jersey dress in navy and ecru. Cap sleeves, relaxed fit. Breton elegance for coastal weekends.","Short_Description__c":"Robe rayee jersey marin bleu ecru","Item_MSRP__c":320,"Image_URL__c":"https://images.unsplash.com/photo-1585487000160-6ebcfceb0d44?w=800&q=80","Style_Keywords__c":"marin,rayure,decontracte,breton,casual,frais,weekend,bord-de-mer","Fit__c":"confort","Available_Sizes_Top__c":"XS,S,M,L,XL","Available_Sizes_Pants__c":""},
    {"ProductCode":"MB-WD-021","Name":"Robe Terracotta Seville","Family":"Womens Ready-to-Wear","Description":"Terracotta linen midi dress with gathered bust and tiered skirt. Warm earth tones for sun-drenched days.","Short_Description__c":"Robe midi lin terracotta volants etages","Item_MSRP__c":460,"Image_URL__c":"https://images.unsplash.com/photo-1583743814966-8936f5b7be1a?w=800&q=80","Style_Keywords__c":"terracotta,boheme,campagne,estival,terre,chaleureux,romantique,artisanal","Fit__c":"ample","Available_Sizes_Top__c":"XS,S,M,L","Available_Sizes_Pants__c":"34,36,38,40"},
    # --- WOMENS READY-TO-WEAR: Tops & Blouses ---
    {"ProductCode":"MB-WD-022","Name":"Blouse Brodee Ile de Re","Family":"Womens Ready-to-Wear","Description":"White cotton voile blouse with delicate floral embroidery and balloon sleeves. Effortless vacation dressing.","Short_Description__c":"Blouse coton blanc broderie florale manches ballon","Item_MSRP__c":280,"Image_URL__c":"https://images.unsplash.com/photo-1564257631407-4deb1f99d992?w=800&q=80","Style_Keywords__c":"broderie,floral,romantique,boheme,blanc,artisanal,delicat,feminin,estival","Fit__c":"ample","Available_Sizes_Top__c":"XS,S,M,L,XL","Available_Sizes_Pants__c":""},
    {"ProductCode":"MB-WD-023","Name":"Top Lin Lavande","Family":"Womens Ready-to-Wear","Description":"Cropped linen top in lavender with smocked back panel and tie straps. Pairs perfectly with high-waisted trousers.","Short_Description__c":"Top court lin lavande dos smocke","Item_MSRP__c":220,"Image_URL__c":"https://images.unsplash.com/photo-1525507119028-ed4c629a60a3?w=800&q=80","Style_Keywords__c":"pastel,lavande,estival,decontracte,frais,doux,leger,printanier","Fit__c":"ajuste","Available_Sizes_Top__c":"XS,S,M,L","Available_Sizes_Pants__c":""},
    {"ProductCode":"MB-WD-024","Name":"Chemisier Vichy Campagne","Family":"Womens Ready-to-Wear","Description":"Gingham check blouse in sage and cream with peter pan collar and covered buttons. Countryside sophistication.","Short_Description__c":"Chemisier vichy sauge col claudine","Item_MSRP__c":260,"Image_URL__c":"https://images.unsplash.com/photo-1598554747436-c9293d6a588f?w=800&q=80","Style_Keywords__c":"vichy,campagne,champetre,classique,retro,bucolique,sage,preppy","Fit__c":"ajuste","Available_Sizes_Top__c":"XS,S,M,L,XL","Available_Sizes_Pants__c":""},
    {"ProductCode":"MB-WD-025","Name":"Mariniere Perros-Guirec","Family":"Womens Ready-to-Wear","Description":"Organic cotton mariniere with navy and ecru stripes. Slightly oversized fit with boat neckline. Breton coast essential.","Short_Description__c":"Mariniere coton bio rayures marine ecru","Item_MSRP__c":180,"Image_URL__c":"https://images.unsplash.com/photo-1576566588028-4147f3842f27?w=800&q=80","Style_Keywords__c":"marin,rayure,breton,decontracte,casual,basique,classique,weekend,coton","Fit__c":"confort","Available_Sizes_Top__c":"XS,S,M,L,XL","Available_Sizes_Pants__c":""},
    {"ProductCode":"MB-WD-026","Name":"Top Crochet Positano","Family":"Womens Ready-to-Wear","Description":"Hand-crocheted cotton top in natural ecru with scalloped hem. Artisanal vacation piece with vintage charm.","Short_Description__c":"Top crochet main coton ecru","Item_MSRP__c":340,"Image_URL__c":"https://images.unsplash.com/photo-1529139574466-a303027c1d8b?w=800&q=80","Style_Keywords__c":"crochet,artisanal,boheme,vintage,ecru,folk,estival,fait-main,romantique","Fit__c":"ample","Available_Sizes_Top__c":"XS,S,M,L","Available_Sizes_Pants__c":""},
    # --- WOMENS READY-TO-WEAR: Bottoms ---
    {"ProductCode":"MB-WD-027","Name":"Pantalon Large Lin Gordes","Family":"Womens Ready-to-Wear","Description":"Wide-leg linen trousers in natural oatmeal with elasticated waist and side pockets. Relaxed Provencal silhouette.","Short_Description__c":"Pantalon large lin naturel taille elastiquee","Item_MSRP__c":320,"Image_URL__c":"https://images.unsplash.com/photo-1594633312681-425c7b97ccd1?w=800&q=80","Style_Keywords__c":"lin,naturel,decontracte,campagne,ample,confort,estival,champetre","Fit__c":"ample","Available_Sizes_Top__c":"","Available_Sizes_Pants__c":"34,36,38,40,42,44"},
    {"ProductCode":"MB-WD-028","Name":"Jean Droit Marais","Family":"Womens Ready-to-Wear","Description":"Straight-leg vintage wash denim in medium blue. High waist, cropped ankle length. Parisian wardrobe essential.","Short_Description__c":"Jean droit taille haute bleu vintage","Item_MSRP__c":280,"Image_URL__c":"https://images.unsplash.com/photo-1541099649105-f69ad21f3246?w=800&q=80","Style_Keywords__c":"denim,basique,decontracte,vintage,parisien,casual,urbain,essentiel","Fit__c":"droit","Available_Sizes_Top__c":"","Available_Sizes_Pants__c":"34,36,38,40,42"},
    {"ProductCode":"MB-WD-029","Name":"Jupe Midi Imprimee Aix","Family":"Womens Ready-to-Wear","Description":"Flowing midi skirt in printed viscose with Provencal paisley motif. Side zip, lined in cotton.","Short_Description__c":"Jupe midi viscose imprime paisley provencal","Item_MSRP__c":350,"Image_URL__c":"https://images.unsplash.com/photo-1577900232427-18219b9166a0?w=800&q=80","Style_Keywords__c":"imprime,boheme,campagne,floral,romantique,provencal,estival,motif","Fit__c":"ample","Available_Sizes_Top__c":"","Available_Sizes_Pants__c":"34,36,38,40,42"},
    {"ProductCode":"MB-WD-030","Name":"Short Taille Haute Biarritz","Family":"Womens Ready-to-Wear","Description":"High-waisted linen shorts in ivory with turn-up hem and belt loops. Polished beach-to-bar silhouette.","Short_Description__c":"Short lin ivoire taille haute ourlet retourne","Item_MSRP__c":240,"Image_URL__c":"https://images.unsplash.com/photo-1591195853828-11db59a44f6b?w=800&q=80","Style_Keywords__c":"estival,lin,decontracte,plage,vacances,frais,chic,casual","Fit__c":"droit","Available_Sizes_Top__c":"","Available_Sizes_Pants__c":"34,36,38,40"},
    # --- WOMENS READY-TO-WEAR: Outerwear & Knitwear ---
    {"ProductCode":"MB-WD-031","Name":"Veste Lin Oversize Etretat","Family":"Womens Ready-to-Wear","Description":"Oversized linen blazer in oatmeal with patch pockets and rolled sleeves. Relaxed tailoring for seaside weekends.","Short_Description__c":"Blazer lin oversize avoine poches plaquees","Item_MSRP__c":480,"Image_URL__c":"https://images.unsplash.com/photo-1591047139829-d91aecb6caea?w=800&q=80","Style_Keywords__c":"lin,oversize,decontracte,naturel,chic,weekend,casual-chic,effortless","Fit__c":"ample","Available_Sizes_Top__c":"XS,S,M,L,XL","Available_Sizes_Pants__c":""},
    {"ProductCode":"MB-WD-032","Name":"Gilet Maille Torsadee Chamonix","Family":"Womens Ready-to-Wear","Description":"Cable-knit wool vest in cream. Cropped fit with scalloped edges. Vintage alpine inspiration meets modern layering.","Short_Description__c":"Gilet maille torsadee laine creme","Item_MSRP__c":360,"Image_URL__c":"https://images.unsplash.com/photo-1578587018452-892bacefd3f2?w=800&q=80","Style_Keywords__c":"maille,vintage,confort,doux,cocooning,classique,retro,artisanal","Fit__c":"ajuste","Available_Sizes_Top__c":"XS,S,M,L","Available_Sizes_Pants__c":""},
    {"ProductCode":"MB-WD-033","Name":"Cardigan Mohair Honfleur","Family":"Womens Ready-to-Wear","Description":"Soft mohair-blend cardigan in powder pink with tortoiseshell buttons. Luxuriously light yet warm.","Short_Description__c":"Cardigan mohair rose poudre boutons ecaille","Item_MSRP__c":420,"Image_URL__c":"https://images.unsplash.com/photo-1614495039153-e9cd13240469?w=800&q=80","Style_Keywords__c":"pastel,rose,doux,romantique,confort,cocooning,delicat,feminin,maille","Fit__c":"confort","Available_Sizes_Top__c":"XS,S,M,L,XL","Available_Sizes_Pants__c":""},
    {"ProductCode":"MB-WD-034","Name":"Veste Jean Vintage Belleville","Family":"Womens Ready-to-Wear","Description":"Cropped denim jacket in faded light wash with raw edges and vintage brass buttons. Cool Parisian off-duty.","Short_Description__c":"Veste jean courte delavee boutons laiton","Item_MSRP__c":380,"Image_URL__c":"https://images.unsplash.com/photo-1544022613-e87ca75a784a?w=800&q=80","Style_Keywords__c":"denim,vintage,decontracte,urbain,casual,retro,rock,parisien","Fit__c":"ajuste","Available_Sizes_Top__c":"XS,S,M,L","Available_Sizes_Pants__c":""},
    {"ProductCode":"MB-WD-035","Name":"Pull Mariniere Cancale","Family":"Womens Ready-to-Wear","Description":"Lightweight cotton knit in cream and navy stripes with boat neckline. Relaxed Breton chic for cool summer evenings.","Short_Description__c":"Pull maille coton rayures marine col bateau","Item_MSRP__c":290,"Image_URL__c":"https://images.unsplash.com/photo-1434389677669-e08b4cda3a32?w=800&q=80","Style_Keywords__c":"marin,rayure,breton,decontracte,casual,classique,frais,weekend","Fit__c":"confort","Available_Sizes_Top__c":"XS,S,M,L,XL","Available_Sizes_Pants__c":""},
    {"ProductCode":"MB-WD-036","Name":"Trench Leger Jardins","Family":"Womens Ready-to-Wear","Description":"Lightweight cotton trench coat in warm sand with tortoiseshell buckle belt. Three-season Parisian layering piece.","Short_Description__c":"Trench coton leger sable boucle ecaille","Item_MSRP__c":680,"Image_URL__c":"https://images.unsplash.com/photo-1554568218-0f1715e72254?w=800&q=80","Style_Keywords__c":"classique,chic,parisien,intemporel,elegant,urbain,sophistique,effortless","Fit__c":"droit","Available_Sizes_Top__c":"XS,S,M,L,XL","Available_Sizes_Pants__c":""},
    {"ProductCode":"MB-WD-037","Name":"Combinaison Lin Noirmoutier","Family":"Womens Ready-to-Wear","Description":"Wide-leg linen jumpsuit in terracotta with adjustable waist drawstring. Effortless one-piece dressing for island days.","Short_Description__c":"Combinaison lin large terracotta lien taille","Item_MSRP__c":450,"Image_URL__c":"https://images.unsplash.com/photo-1509631179647-0177331693ae?w=800&q=80","Style_Keywords__c":"lin,terracotta,decontracte,estival,boheme,vacances,naturel,effortless","Fit__c":"ample","Available_Sizes_Top__c":"XS,S,M,L","Available_Sizes_Pants__c":"34,36,38,40"},
    {"ProductCode":"MB-WD-038","Name":"Robe Chemise Lin Uzès","Family":"Womens Ready-to-Wear","Description":"Shirt dress in washed linen with horn buttons and adjustable cuff. Can be worn open as a lightweight duster.","Short_Description__c":"Robe chemise lin lave boutons corne","Item_MSRP__c":390,"Image_URL__c":"https://images.unsplash.com/photo-1485968579580-b6d095142e6e?w=800&q=80","Style_Keywords__c":"lin,decontracte,naturel,campagne,versatile,casual-chic,effortless,minimaliste","Fit__c":"droit","Available_Sizes_Top__c":"XS,S,M,L,XL","Available_Sizes_Pants__c":"34,36,38,40,42"},
    {"ProductCode":"MB-WD-039","Name":"Jupe Boutonnee Lourmarin","Family":"Womens Ready-to-Wear","Description":"Button-front midi skirt in olive cotton twill with patch pockets. Countryside sophistication with a relaxed edge.","Short_Description__c":"Jupe midi coton olive boutonnee poches","Item_MSRP__c":310,"Image_URL__c":"https://images.unsplash.com/photo-1583496661160-fb5886a0aaaa?w=800&q=80","Style_Keywords__c":"olive,campagne,champetre,decontracte,naturel,casual-chic,vintage,pratique","Fit__c":"droit","Available_Sizes_Top__c":"","Available_Sizes_Pants__c":"34,36,38,40,42"},
    {"ProductCode":"MB-WD-040","Name":"Pull Alpaga Megeve","Family":"Womens Ready-to-Wear","Description":"Chunky alpaca-wool blend sweater in heather oatmeal. Relaxed fit with ribbed cuffs. Weekend mountain luxury.","Short_Description__c":"Pull alpaga melange avoine maille epaisse","Item_MSRP__c":520,"Image_URL__c":"https://images.unsplash.com/photo-1576566588028-4147f3842f27?w=800&q=80","Style_Keywords__c":"maille,confort,cocooning,naturel,chaleureux,doux,hiver,montagne,luxueux","Fit__c":"confort","Available_Sizes_Top__c":"XS,S,M,L,XL","Available_Sizes_Pants__c":""},
    # --- WOMENS SHOES ---
    {"ProductCode":"MB-WS-008","Name":"Espadrilles Compensees Collioure","Family":"Womens Shoes","Description":"Wedge espadrilles in natural canvas with jute platform sole and ankle lace-up ribbons. Mediterranean summer essential.","Short_Description__c":"Espadrilles compensees toile jute lacets","Item_MSRP__c":280,"Image_URL__c":"https://images.unsplash.com/photo-1595341888016-a392ef81b7de?w=800&q=80","Style_Keywords__c":"estival,boheme,vacances,naturel,decontracte,artisanal,mediterranean,champetre","Shoe_Type__c":"sandale","Available_Sizes_Shoes__c":"5,5.5,6,6.5,7,7.5,8,8.5,9"},
    {"ProductCode":"MB-WS-009","Name":"Sandales Tressees Capri","Family":"Womens Shoes","Description":"Flat braided leather sandals in cognac. Handcrafted in Italy with cushioned insole. Timeless Mediterranean elegance.","Short_Description__c":"Sandales cuir tresse cognac artisanal","Item_MSRP__c":320,"Image_URL__c":"https://images.unsplash.com/photo-1603487742131-4160ec999306?w=800&q=80","Style_Keywords__c":"artisanal,cuir,decontracte,estival,naturel,classique,mediterranean,vacances","Shoe_Type__c":"sandale","Available_Sizes_Shoes__c":"5,5.5,6,6.5,7,7.5,8,8.5,9"},
    {"ProductCode":"MB-WS-010","Name":"Babies Vernies Montmartre","Family":"Womens Shoes","Description":"Patent leather Mary Jane flats in cherry red with rounded toe and adjustable strap. Retro Parisian charm.","Short_Description__c":"Babies cuir verni rouge cerise retro","Item_MSRP__c":360,"Image_URL__c":"https://images.unsplash.com/photo-1566150902887-9679ecc155ba?w=800&q=80","Style_Keywords__c":"retro,vintage,rouge,feminin,parisien,chic,classique,romantique","Shoe_Type__c":"ballerine","Available_Sizes_Shoes__c":"5,5.5,6,6.5,7,7.5,8,8.5,9"},
    {"ProductCode":"MB-WS-011","Name":"Sneakers Cuir Blanc Oberkampf","Family":"Womens Shoes","Description":"Minimalist white leather sneakers with gold eyelet detail and gum sole. Clean lines for every day.","Short_Description__c":"Sneakers cuir blanc detail or semelle gomme","Item_MSRP__c":290,"Image_URL__c":"https://images.unsplash.com/photo-1595950653106-6c9ebd614d3a?w=800&q=80","Style_Keywords__c":"minimaliste,blanc,casual,urbain,moderne,basique,decontracte,essentiel","Shoe_Type__c":"sneaker","Available_Sizes_Shoes__c":"5,5.5,6,6.5,7,7.5,8,8.5,9"},
    {"ProductCode":"MB-WS-012","Name":"Bottines Daim Camel Saint-Sulpice","Family":"Womens Shoes","Description":"Suede ankle boots in warm camel with stacked wooden heel and side zip. Autumn layering made chic.","Short_Description__c":"Bottines daim camel talon bois zip lateral","Item_MSRP__c":480,"Image_URL__c":"https://images.unsplash.com/photo-1543163521-1bf539c55dd2?w=800&q=80","Style_Keywords__c":"daim,camel,automne,chic,boheme,urbain,chaleureux,naturel","Shoe_Type__c":"bottine","Available_Sizes_Shoes__c":"5,5.5,6,6.5,7,7.5,8,8.5,9"},
    {"ProductCode":"MB-WS-013","Name":"Mocassins Dores Canal Saint-Martin","Family":"Womens Shoes","Description":"Metallic gold leather loafers with soft leather lining and flexible sole. Dressed-up casual Parisian essential.","Short_Description__c":"Mocassins cuir dore souple doublure cuir","Item_MSRP__c":380,"Image_URL__c":"https://images.unsplash.com/photo-1582897085656-c636d006a246?w=800&q=80","Style_Keywords__c":"dore,chic,decontracte,elegant,parisien,moderne,raffine,casual-chic","Shoe_Type__c":"loafer","Available_Sizes_Shoes__c":"5,5.5,6,6.5,7,7.5,8,8.5,9"},
    # --- BAGS ---
    {"ProductCode":"MB-BA-011","Name":"Panier Osier Saint-Tropez","Family":"Bags","Description":"Woven straw basket bag with leather handles and cotton lining. The quintessential French market bag elevated.","Short_Description__c":"Panier osier anses cuir doublure coton","Item_MSRP__c":280,"Image_URL__c":"https://images.unsplash.com/photo-1590874103328-eac38a683ce7?w=800&q=80","Style_Keywords__c":"osier,estival,naturel,artisanal,boheme,vacances,champetre,plage"},
    {"ProductCode":"MB-BA-012","Name":"Cabas Toile Canvas Rivoli","Family":"Bags","Description":"Heavy-duty canvas tote in ecru with navy Maison Beaulieu monogram print and leather trims. Daily essential.","Short_Description__c":"Cabas toile ecru monogramme marine cuir","Item_MSRP__c":220,"Image_URL__c":"https://images.unsplash.com/photo-1591561954557-26941169b49e?w=800&q=80","Style_Keywords__c":"toile,casual,decontracte,basique,pratique,urbain,essentiel,quotidien"},
    {"ProductCode":"MB-BA-013","Name":"Sac Seau Cuir Miel Batignolles","Family":"Bags","Description":"Bucket bag in honey-toned vegetable-tanned leather with drawstring closure and adjustable crossbody strap.","Short_Description__c":"Sac seau cuir vegetal miel bandouliere","Item_MSRP__c":580,"Image_URL__c":"https://images.unsplash.com/photo-1559563458-527698bf5295?w=800&q=80","Style_Keywords__c":"cuir,naturel,artisanal,casual-chic,decontracte,boheme,vintage,chaleureux"},
    {"ProductCode":"MB-BA-014","Name":"Pochette Raphia Antibes","Family":"Bags","Description":"Oversized raffia clutch in natural with embroidered MB initials in gold thread. Evening at the beach club essential.","Short_Description__c":"Pochette raphia naturel broderie or MB","Item_MSRP__c":340,"Image_URL__c":"https://images.unsplash.com/photo-1575032617751-6ddec2089882?w=800&q=80","Style_Keywords__c":"raphia,estival,artisanal,naturel,boheme,vacances,chic,plage"},
    {"ProductCode":"MB-BA-015","Name":"Sac Bandouliere Cuir Olive Le Marais","Family":"Bags","Description":"Compact crossbody bag in olive green leather with gold hardware and accordion gusset. Hands-free Parisian exploring.","Short_Description__c":"Sac bandouliere cuir olive quincaillerie or","Item_MSRP__c":460,"Image_URL__c":"https://images.unsplash.com/photo-1584917865442-de89df76afd3?w=800&q=80","Style_Keywords__c":"olive,cuir,urbain,pratique,chic,decontracte,moderne,parisien"},
    {"ProductCode":"MB-BA-016","Name":"Sac Cabas Lin Brode Arcachon","Family":"Bags","Description":"Oversized linen tote with hand-embroidered wildflower motif and leather base. Market days to aperitifs.","Short_Description__c":"Cabas lin brode fleurs sauvages base cuir","Item_MSRP__c":320,"Image_URL__c":"https://images.unsplash.com/photo-1548036328-c9fa89d128fa?w=800&q=80","Style_Keywords__c":"lin,broderie,artisanal,floral,champetre,boheme,campagne,romantique"},
    # --- ACCESSORIES ---
    {"ProductCode":"MB-AC-016","Name":"Chapeau de Paille Riviera","Family":"Accessories","Description":"Wide-brim straw hat with grosgrain ribbon trim in navy. Sun protection with French Riviera panache.","Short_Description__c":"Chapeau paille bord large ruban marine","Item_MSRP__c":180,"Image_URL__c":"https://images.unsplash.com/photo-1521369909029-2afed882baee?w=800&q=80","Style_Keywords__c":"estival,vacances,plage,naturel,classique,riviera,decontracte,chic"},
    {"ProductCode":"MB-AC-017","Name":"Foulard Imprime Floral Grasse","Family":"Accessories","Description":"Silk-cotton blend bandana scarf with hand-painted floral print inspired by Grasse perfume gardens.","Short_Description__c":"Foulard soie-coton imprime floral peint main","Item_MSRP__c":120,"Image_URL__c":"https://images.unsplash.com/photo-1606760227091-3dd870d97f1d?w=800&q=80","Style_Keywords__c":"floral,imprime,boheme,artisanal,romantique,printanier,campagne,coloré"},
    {"ProductCode":"MB-AC-018","Name":"Collier Coquillages Porquerolles","Family":"Accessories","Description":"Delicate gold-plated chain necklace with freshwater pearl and cowrie shell charms. Ocean-inspired bohemian elegance.","Short_Description__c":"Collier or perle eau douce coquillage cowrie","Item_MSRP__c":220,"Image_URL__c":"https://images.unsplash.com/photo-1573408301185-9146fe634ad0?w=800&q=80","Style_Keywords__c":"boheme,naturel,estival,delicat,romantique,artisanal,plage,feminin"},
    {"ProductCode":"MB-AC-019","Name":"Ceinture Tressee Cuir Aix","Family":"Accessories","Description":"Braided leather belt in cognac with antique brass buckle. Artisan craftsmanship for relaxed tailoring.","Short_Description__c":"Ceinture cuir tresse cognac boucle laiton","Item_MSRP__c":160,"Image_URL__c":"https://images.unsplash.com/photo-1624222247344-550fb60583dc?w=800&q=80","Style_Keywords__c":"cuir,artisanal,decontracte,classique,naturel,vintage,casual-chic,cognac"},
    {"ProductCode":"MB-AC-020","Name":"Boucles Creoles Or Marseille","Family":"Accessories","Description":"Medium gold vermeil hoop earrings with brushed satin finish. Understated everyday glamour.","Short_Description__c":"Creoles or vermeil finition brossee satin","Item_MSRP__c":190,"Image_URL__c":"https://images.unsplash.com/photo-1611652022419-a9419f74343d?w=800&q=80","Style_Keywords__c":"or,elegant,minimaliste,feminin,classique,quotidien,raffine,moderne"},
    {"ProductCode":"MB-AC-021","Name":"Lunettes Ecaille Miel Cannes","Family":"Accessories","Description":"Oversized cat-eye sunglasses in honey tortoiseshell acetate with gradient brown lenses. Cinema glamour revisited.","Short_Description__c":"Lunettes soleil cat-eye ecaille miel verres degrades","Item_MSRP__c":280,"Image_URL__c":"https://images.unsplash.com/photo-1511499767150-a48a237f0083?w=800&q=80","Style_Keywords__c":"retro,glamour,estival,chic,classique,vintage,feminin,vacances"},
    {"ProductCode":"MB-AC-022","Name":"Bandeau Soie Motif Olive","Family":"Accessories","Description":"Silk headband with olive branch print on cream background. Effortless hair accessory with Mediterranean soul.","Short_Description__c":"Bandeau soie motif olive sur creme","Item_MSRP__c":95,"Image_URL__c":"https://images.unsplash.com/photo-1520903920243-00d872a2d1c9?w=800&q=80","Style_Keywords__c":"soie,champetre,naturel,boheme,feminin,delicat,artisanal,printanier"},
    {"ProductCode":"MB-AC-023","Name":"Bracelet Jonc Email Sezanne","Family":"Accessories","Description":"Slim enamel bangle in terracotta and gold with hand-painted geometric motif. Stackable Mediterranean charm.","Short_Description__c":"Jonc email terracotta or motif geometrique","Item_MSRP__c":140,"Image_URL__c":"https://images.unsplash.com/photo-1573408301185-9146fe634ad0?w=800&q=80","Style_Keywords__c":"terracotta,artisanal,boheme,colore,folk,feminin,delicat,mediterranean"},
    # --- FRAGRANCES ---
    {"ProductCode":"MB-PF-005","Name":"Jardin Sauvage - EDP 50ml","Family":"Fragrances","Description":"Wild garden eau de parfum. Top notes of fig leaf and bergamot, heart of jasmine and peony, base of white musk and cedarwood. A walk through a Provencal garden at dawn.","Short_Description__c":"EDP 50ml figuier bergamote jasmin pivoine","Item_MSRP__c":165,"Image_URL__c":"https://images.unsplash.com/photo-1592945403244-b3fbafd7f539?w=800&q=80","Style_Keywords__c":"floral,naturel,champetre,frais,printanier,romantique,feminin,bucolique"},
    {"ProductCode":"MB-PF-006","Name":"Lin Blanc - EDP 75ml","Family":"Fragrances","Description":"Clean linen eau de parfum. Fresh cotton blossom, white tea, and soft sandalwood. The scent of sun-dried sheets in a country house.","Short_Description__c":"EDP 75ml coton fleur the blanc santal","Item_MSRP__c":185,"Image_URL__c":"https://images.unsplash.com/photo-1588405748880-12d1d2a59f75?w=800&q=80","Style_Keywords__c":"lin,frais,naturel,doux,minimaliste,propre,campagne,delicat"},
    # --- HOME ---
    {"ProductCode":"MB-HM-007","Name":"Nappe Lin Lave Campagne","Family":"Home","Description":"Stonewashed linen tablecloth in natural ecru with hand-stitched hem. Sets the scene for long Provencal lunches.","Short_Description__c":"Nappe lin lave ecru ourlet main 180x270cm","Item_MSRP__c":280,"Image_URL__c":"https://images.unsplash.com/photo-1616046229478-9901c5536a45?w=800&q=80","Style_Keywords__c":"lin,naturel,campagne,artisanal,champetre,ecru,bucolique,convivial"},
    {"ProductCode":"MB-HM-008","Name":"Bougie Figuier Mediterranee","Family":"Home","Description":"Fig tree scented candle in handmade ceramic pot. Green fig, warm amber, and sun-baked earth. 280g, 45h burn.","Short_Description__c":"Bougie figuier ambre ceramique artisanale 280g","Item_MSRP__c":68,"Image_URL__c":"https://images.unsplash.com/photo-1603006905003-be475563bc59?w=800&q=80","Style_Keywords__c":"artisanal,naturel,mediterranean,chaleureux,cocooning,champetre,figuier,ceramique"},
]


# ============================================================
# MAIN EXECUTION
# ============================================================
token = get_token()
print("Token acquired")

# --- Step 1: Fix existing bad images ---
print("\n=== STEP 1: Fixing existing bad images ===")
url = f"{INSTANCE}/services/data/v62.0/query?q=" + urllib.parse.quote(
    "SELECT Id, ProductCode FROM Product2 WHERE ProductCode IN ('" + "','".join(IMAGE_FIXES.keys()) + "')")
req = urllib.request.Request(url, headers={"Authorization": f"Bearer {token}"})
products = json.loads(urllib.request.urlopen(req).read())["records"]
code_to_id = {p["ProductCode"]: p["Id"] for p in products}

for code, new_url in IMAGE_FIXES.items():
    pid = code_to_id.get(code)
    if pid and sf_patch(token, "Product2", pid, {"Image_URL__c": new_url}):
        print(f"  Fixed: {code}")
    else:
        print(f"  FAIL: {code}")

# --- Step 2: Create 50 new products ---
print(f"\n=== STEP 2: Creating {len(NEW_PRODUCTS)} new products ===")
created = 0
failed = 0
for p in NEW_PRODUCTS:
    fields = {
        "Name": p["Name"],
        "ProductCode": p["ProductCode"],
        "Family": p["Family"],
        "Description": p["Description"],
        "IsActive": True,
    }
    # Add optional fields
    for f in ["Short_Description__c","Item_MSRP__c","Image_URL__c","Style_Keywords__c","Fit__c",
              "Available_Sizes_Top__c","Available_Sizes_Pants__c","Available_Sizes_Shoes__c","Shoe_Type__c"]:
        if f in p and p[f]:
            fields[f] = p[f]

    pid = sf_create(token, "Product2", fields)
    if pid:
        created += 1
        if created % 10 == 0:
            print(f"  ... {created} created")
    else:
        failed += 1
        print(f"  FAIL: {p['ProductCode']} - {p['Name']}")

print(f"\nDone: {created} created, {failed} failed")
print(f"Total products now: 77 existing + {created} new = {77 + created}")
