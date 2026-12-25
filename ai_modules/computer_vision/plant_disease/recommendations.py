"""Agricultural knowledge base and recommendation engine for PlantVillage diseases."""

from __future__ import annotations

from typing import Any, Dict, List

EDUCATIONAL_DISCLAIMER = (
    "Educational Guidance Notice: These recommendations provide general agricultural and integrated pest "
    "management (IPM) best practices based on university extension references. They do not constitute "
    "site-specific agronomic prescriptions or chemical dosage instructions. Always consult your local "
    "agricultural extension office or a certified agronomist and follow local regulations before applying "
    "any crop protection product."
)

AGRICULTURAL_REFERENCES = [
    "Cornell University Vegetable MD Online / Cornell Integrated Pest Management",
    "University of California Agriculture and Natural Resources (UC IPM)",
    "USDA Agricultural Research Service & American Phytopathological Society (APS)",
]

# Disease-keyed agricultural profiles covering all PlantVillage conditions
_DISEASE_PROFILES: Dict[str, Dict[str, Any]] = {
    "Healthy": {
        "disease_description": "No characteristic foliar disease lesions or pathogen symptoms were detected on the leaf sample.",
        "pathogen_or_cause": "None detected (healthy foliar tissue).",
        "symptoms": [
            "Uniform natural green leaf coloration without necrotic spots, concentric rings, or powdery coating.",
            "Intact leaf margins with no visible wilting, curling, or mosaic mottling.",
        ],
        "possible_causes": ["Normal plant growth under adequate light, moisture, and nutrient balance."],
        "prevention_methods": [
            "Continue routine weekly scouting of both upper and lower leaf surfaces.",
            "Maintain balanced irrigation at the root zone rather than overhead watering.",
            "Ensure proper plant spacing to promote airflow and dry foliage quickly after rain or dew.",
        ],
        "treatment_guidance": [
            "No disease treatment is required at this time.",
            "Keep monitoring nearby plants and remove lower senescent leaves touching soil.",
        ],
        "agricultural_best_practices": [
            "Practice multi-year crop rotation with non-host species.",
            "Sanitize pruning tools between plots and maintain soil organic matter and drainage.",
        ],
    },
    "Early Blight": {
        "disease_description": "A common fungal leaf-spotting disease (typically caused by Alternaria solani or Alternaria linariae) affecting solanaceous crops such as potato and tomato.",
        "pathogen_or_cause": "Fungal pathogen (Alternaria spp.) surviving in infected crop residue, soil, and volunteer hosts.",
        "symptoms": [
            "Dark brown to black lesions with characteristic concentric target-like rings on older, lower leaves first.",
            "Yellowing (chlorotic halo) surrounding expanding necrotic spots.",
            "Premature defoliation progressing upward when warm, humid weather persists.",
        ],
        "possible_causes": [
            "Warm temperatures paired with alternating wet/humid periods or heavy dew.",
            "Rain splash or overhead irrigation dispersing fungal spores from soil and lower debris.",
            "Plant stress from low nitrogen, drought stress, or dense unpruned canopies.",
        ],
        "prevention_methods": [
            "Rotate out of potato, tomato, and related nightshade crops for 2 to 3 years.",
            "Use certified disease-free seed tubers or transplants and resistant/tolerant varieties.",
            "Apply organic mulch beneath plants to block soil-borne spore splash onto lower leaves.",
            "Avoid overhead irrigation; water early in the day at soil level.",
        ],
        "treatment_guidance": [
            "Prune and remove heavily infected lower leaves promptly; do not compost diseased foliage.",
            "Improve canopy airflow through staking, pruning, and wider plant spacing.",
            "Consult local agricultural extension guidelines for approved protectant management schedules when disease pressure is high.",
        ],
        "agricultural_best_practices": [
            "Destroy or incorporate crop debris after harvest to reduce overwintering inoculum.",
            "Maintain balanced fertility (avoiding severe nitrogen deficiency) so foliage resists infection.",
        ],
    },
    "Late Blight": {
        "disease_description": "A destructive oomycete disease caused by Phytophthora infestans capable of rapid defoliation and tuber/fruit rot under cool, wet conditions.",
        "pathogen_or_cause": "Oomycete (water mold) Phytophthora infestans spread by wind-borne sporangia and infected tubers/transplants.",
        "symptoms": [
            "Irregular, water-soaked pale green to dark brown/black lesions on leaves and stems.",
            "Pale yellow-green border around expanding dark lesions without sharp concentric rings.",
            "Fine white/grayish sporulating growth visible on the underside of leaves in humid conditions.",
        ],
        "possible_causes": [
            "Cool to moderate temperatures with prolonged leaf wetness, fog, or frequent rain.",
            "Wind-blown spores arriving from nearby infected fields, cull piles, or volunteer plants.",
        ],
        "prevention_methods": [
            "Plant certified late-blight-free seed tubers and inspect transplants carefully before planting.",
            "Eliminate potato cull piles and volunteer potato/tomato plants early in the season.",
            "Maximize airflow and avoid late-evening overhead irrigation.",
        ],
        "treatment_guidance": [
            "Isolate and remove severely infected plants immediately in bags to limit spore spread to neighboring crops.",
            "Contact your local agricultural extension office immediately for regionally approved late-blight containment and protectant protocols.",
        ],
        "agricultural_best_practices": [
            "Monitor regional blight forecasting alerts during cool, damp weather.",
            "Harvest tubers only after vines have fully died back to prevent tuber infection.",
        ],
    },
    "Bacterial Spot": {
        "disease_description": "A bacterial foliar and fruit disease caused by Xanthomonas species affecting tomato, pepper, and stone fruits such as peach.",
        "pathogen_or_cause": "Seed-borne and debris-borne Xanthomonas bacteria spread by water splash and handling.",
        "symptoms": [
            "Small, water-soaked circular spots that turn dark brown to black, sometimes with a yellow halo.",
            "Shot-hole appearance when necrotic centers drop out (especially on peach/stone fruit leaves).",
            "Leaf yellowing and premature leaf drop in severe outbreaks.",
        ],
        "possible_causes": [
            "Warm, rainy weather or overhead watering splashing bacteria across foliage.",
            "Contaminated seed, transplants, tools, or working in fields while leaves are wet.",
        ],
        "prevention_methods": [
            "Start with certified pathogen-free seed and clean transplants.",
            "Avoid working among plants when foliage is wet with dew or rain.",
            "Rotate away from susceptible host crops for at least 2 years.",
        ],
        "treatment_guidance": [
            "Remove heavily affected leaves and keep foliage dry with drip irrigation.",
            "Sanitize pruning tools and stakes between plants.",
            "Follow locally approved extension guidance for bacterial management options.",
        ],
        "agricultural_best_practices": [
            "Control solanaceous weeds and bury or remove infected crop residue after harvest.",
        ],
    },
    "Leaf Mold": {
        "disease_description": "A fungal foliar disease caused by Passalora fulva (formerly Fulvia fulva), common in high-humidity greenhouses and dense tomato canopies.",
        "pathogen_or_cause": "Fungal pathogen thriving when relative humidity exceeds 85%.",
        "symptoms": [
            "Pale green to yellowish spots on the upper leaf surface.",
            "Olive-green to velvety purplish-brown fungal mold patches on the corresponding leaf underside.",
            "Curling, withering, and premature drop of older leaves.",
        ],
        "possible_causes": [
            "Poor ventilation and prolonged high relative humidity in greenhouses or dense plantings.",
        ],
        "prevention_methods": [
            "Ventilate greenhouses and space plants to keep relative humidity below 85%.",
            "Select leaf-mold-resistant cultivars and use drip irrigation.",
        ],
        "treatment_guidance": [
            "Remove and dispose of affected lower leaves cleanly to reduce spore load.",
            "Increase air circulation and morning heating/venting to eliminate leaf condensation.",
        ],
        "agricultural_best_practices": [
            "Thoroughly clean greenhouse structures and stakes between growing cycles.",
        ],
    },
    "Septoria Leaf Spot": {
        "disease_description": "A fungal foliar disease caused by Septoria lycopersici producing numerous small circular spots on lower tomato leaves.",
        "pathogen_or_cause": "Fungal pathogen overwintering on infected plant debris and solanaceous weeds.",
        "symptoms": [
            "Numerous small circular lesions (1–3 mm) with dark brown margins and tan or gray centers.",
            "Tiny black fruiting bodies (pycnidia) often visible in lesion centers under magnification.",
            "Lower leaves turn yellow and drop, progressing upward.",
        ],
        "possible_causes": [
            "Splash from rain or overhead watering onto lower leaves in warm, humid weather.",
        ],
        "prevention_methods": [
            "Mulch around plant bases and stake plants off the ground.",
            "Rotate crops and remove nightshade weeds such as horsenettle.",
        ],
        "treatment_guidance": [
            "Prune off spotted lower leaves and sanitize tools after pruning.",
            "Water strictly at the base and follow local extension protectant guidance if needed.",
        ],
        "agricultural_best_practices": [
            "Remove and destroy infected vines at season end rather than leaving debris on the soil surface.",
        ],
    },
    "Spider Mites (Two-Spotted Spider Mite)": {
        "disease_description": "Foliar feeding damage caused by tiny arachnid pests (Tetranychus urticae) rather than a fungal or bacterial pathogen.",
        "pathogen_or_cause": "Two-spotted spider mites piercing leaf cells to feed on plant sap.",
        "symptoms": [
            "Fine pale yellow or whitish stippling (pinpoint dots) across upper leaf surfaces.",
            "Bronzing, drying, and curling of heavily infested leaves.",
            "Fine silky webbing on leaf undersides and stem junctions.",
        ],
        "possible_causes": [
            "Hot, dry, dusty conditions and drought-stressed plants.",
            "Disruption of natural predatory insects.",
        ],
        "prevention_methods": [
            "Avoid drought stress and keep roadways/borders low in dust.",
            "Conserve beneficial predatory mites and insects.",
        ],
        "treatment_guidance": [
            "Inspect leaf undersides with a hand lens to confirm active mites before acting.",
            "Prune heavily webbed foliage and rinse/manage dust; consult local extension guidance for approved biological or horticultural controls.",
        ],
        "agricultural_best_practices": [
            "Monitor field edges early during hot, dry spells before populations explode.",
        ],
    },
    "Target Spot": {
        "disease_description": "A fungal disease caused by Corynespora cassiicola creating zonate necrotic lesions on tomato foliage and fruit.",
        "pathogen_or_cause": "Fungal pathogen surviving on crop debris and spreading via air currents and splash.",
        "symptoms": [
            "Small brown spots enlarging into circular lesions with faint concentric rings and light-brown centers.",
            "Surrounded by a yellow halo; severe lesions coalesce and cause leaf drop.",
        ],
        "possible_causes": [
            "Warm temperatures combined with high humidity and extended leaf wetness.",
        ],
        "prevention_methods": [
            "Increase plant spacing, prune lower suckers, and avoid overhead irrigation.",
            "Rotate crops and clear old plant debris promptly.",
        ],
        "treatment_guidance": [
            "Remove severely spotted lower leaves and improve canopy ventilation.",
            "Consult local extension guidance for approved foliar disease management programs.",
        ],
        "agricultural_best_practices": [
            "Maintain clean field margins and balanced fertilization.",
        ],
    },
    "Tomato Yellow Leaf Curl Virus": {
        "disease_description": "A viral disease transmitted by whiteflies (Bemisia tabaci) that severely stunts tomato growth and yield.",
        "pathogen_or_cause": "Begomovirus vectored by silverleaf/sweetpotato whiteflies.",
        "symptoms": [
            "Upward cupping and curling of young leaves with bright yellowing along leaf margins and between veins.",
            "Markedly stunted plant growth, shortened internodes, and blossom drop.",
        ],
        "possible_causes": [
            "Feeding by virus-carrying whiteflies, especially early in crop establishment.",
        ],
        "prevention_methods": [
            "Use virus-resistant tomato cultivars and insect-free transplants.",
            "Control whitefly vectors early using physical exclusion netting or yellow sticky monitoring traps.",
            "Remove nearby weed hosts.",
        ],
        "treatment_guidance": [
            "Chemical sprays cannot cure an already virus-infected plant.",
            "Rogue (remove and bag) infected plants early to stop whiteflies from spreading the virus to healthy plants.",
        ],
        "agricultural_best_practices": [
            "Maintain a host-free period between tomato crops and manage regional whitefly populations.",
        ],
    },
    "Tomato Mosaic Virus": {
        "disease_description": "A highly contagious tobamovirus affecting tomato foliage and fruit quality through mechanical contact.",
        "pathogen_or_cause": "Tomato mosaic virus (ToMV) transmitted via contaminated seed, tools, hands, and plant debris.",
        "symptoms": [
            "Light and dark green mottled (mosaic) patterns on leaves.",
            "Narrowed, fern-like, or distorted young leaflets and occasional stunting.",
        ],
        "possible_causes": [
            "Mechanical spread during pruning, tying, or transplanting, or infected seed.",
        ],
        "prevention_methods": [
            "Plant ToMV-resistant varieties and certified clean seed.",
            "Wash hands thoroughly with soap and sanitize tools before handling plants.",
        ],
        "treatment_guidance": [
            "Infected plants cannot be cured; carefully remove and destroy symptomatic plants without brushing healthy neighbors.",
            "Avoid using tobacco products near solanaceous crops.",
        ],
        "agricultural_best_practices": [
            "Rotate out of solanaceous crops and sanitize greenhouse benches and stakes.",
        ],
    },
    "Apple Scab": {
        "disease_description": "A fungal disease caused by Venturia inaequalis producing olive-dark scabby lesions on apple leaves and fruit.",
        "pathogen_or_cause": "Fungal pathogen overwintering in fallen infected apple leaves.",
        "symptoms": [
            "Velvety olive-green to dark brown circular spots on upper and lower leaf surfaces.",
            "Twisted, puckered leaves and premature leaf drop in heavy infections.",
        ],
        "possible_causes": [
            "Cool, wet spring weather releasing ascospores from overwintered leaf litter.",
        ],
        "prevention_methods": [
            "Plant scab-resistant apple cultivars.",
            "Rake, shred, or compost/remove fallen leaves in autumn to eliminate overwintering spores.",
            "Prune trees to open the canopy for rapid drying.",
        ],
        "treatment_guidance": [
            "Focus on orchard sanitation and canopy pruning.",
            "Consult local tree-fruit extension bulletins for regionally approved spring protection timing.",
        ],
        "agricultural_best_practices": [
            "Maintain open tree architecture and monitor spring wetting periods.",
        ],
    },
    "Black Rot": {
        "disease_description": "A fungal disease affecting apple ('frogeye leaf spot') and grape berries/foliage.",
        "pathogen_or_cause": "Fungal pathogen (Botryosphaeria obtusa on apple; Guignardia bidwellii on grape) overwintering in mummified fruit and dead wood.",
        "symptoms": [
            "Small purple specks enlarging into circular brown lesions with distinct dark margins ('frogeye' pattern on apple or reddish-brown spots with black pycnidia on grape).",
        ],
        "possible_causes": [
            "Warm, humid spring/summer rains dispersing spores from mummified fruits or dead cankers.",
        ],
        "prevention_methods": [
            "Remove mummified fruit and prune out dead wood/cankers during dormancy.",
            "Open canopy through winter pruning to speed leaf drying.",
        ],
        "treatment_guidance": [
            "Sanitize infected mummies and dead shoots from the orchard or vineyard.",
            "Refer to local viticulture or orchard extension guides for approved seasonal management.",
        ],
        "agricultural_best_practices": [
            "Combine strict winter sanitation with balanced canopy management.",
        ],
    },
    "Cedar Apple Rust": {
        "disease_description": "A heteroecious fungal rust (Gymnosporangium juniperi-virginianae) requiring both apple/crabapple and eastern red cedar/juniper hosts.",
        "pathogen_or_cause": "Rust fungus cycling between Juniperus species and Malus hosts.",
        "symptoms": [
            "Bright yellow-orange spots on upper apple leaf surfaces, often with tiny black dots in the center.",
            "Tube-like projections on the leaf underside later in summer.",
        ],
        "possible_causes": [
            "Spring rain events carrying spores from nearby cedar/juniper galls onto emerging apple leaves.",
        ],
        "prevention_methods": [
            "Select rust-resistant apple varieties.",
            "Remove galls from nearby ornamental junipers or increase separation from wild red cedars if practical.",
        ],
        "treatment_guidance": [
            "Remove severely spotted foliage on small trees and inspect nearby junipers for woody galls in late winter.",
            "Consult local extension advice for early-season protective timing if trees are high-value.",
        ],
        "agricultural_best_practices": [
            "Combine resistant rootstocks/cultivars with winter gall removal.",
        ],
    },
    "Powdery Mildew": {
        "disease_description": "A fungal disease producing white powdery superficial mycelium across leaves of cherry, squash, and other crops.",
        "pathogen_or_cause": "Obligate biotrophic powdery mildew fungi thriving in warm days and humid nights without requiring free water.",
        "symptoms": [
            "White to grayish powdery patches on upper and lower leaf surfaces and young shoots.",
            "Leaf curling, yellowing, and premature senescence in severe cases.",
        ],
        "possible_causes": [
            "Dense shaded foliage, high relative humidity, and moderate warm temperatures.",
        ],
        "prevention_methods": [
            "Plant powdery-mildew-resistant varieties.",
            "Provide full sunlight, adequate spacing, and avoid excessive nitrogen fertilization.",
        ],
        "treatment_guidance": [
            "Prune severely mildewed leaves and improve air circulation.",
            "Consult local extension recommendations for approved organic or conventional protectants.",
        ],
        "agricultural_best_practices": [
            "Scout shaded inner canopy leaves weekly during warm, dry-day/humid-night periods.",
        ],
    },
    "Cercospora / Gray Leaf Spot": {
        "disease_description": "A foliar fungal disease of maize (corn) caused by Cercospora zeae-maydis reducing photosynthetic leaf area.",
        "pathogen_or_cause": "Fungal pathogen overwintering in corn residue on the soil surface.",
        "symptoms": [
            "Small tan spots expanding into narrow, rectangular grayish-tan lesions restricted cleanly by leaf veins.",
            "Lesions coalesce into large blighted areas on lower leaves first.",
        ],
        "possible_causes": [
            "Continuous corn planting with surface residue and prolonged warm, humid/foggy weather.",
        ],
        "prevention_methods": [
            "Select corn hybrids with strong gray leaf spot resistance ratings.",
            "Rotate crops with soybeans or other non-hosts and manage infected surface residue.",
        ],
        "treatment_guidance": [
            "Monitor disease progression relative to tasseling/silking stage and consult regional extension thresholds before any intervention.",
        ],
        "agricultural_best_practices": [
            "Prioritize resistant hybrids and 1–2 year rotation out of corn in humid valleys.",
        ],
    },
    "Common Rust": {
        "disease_description": "A fungal disease of maize caused by Puccinia sorghi forming brick-red pustules on leaf surfaces.",
        "pathogen_or_cause": "Wind-borne rust urediniospores arriving from southern overwintering regions.",
        "symptoms": [
            "Cinnamon-brown to brick-red elongated pustules scattered on both upper and lower leaf surfaces.",
            "Pustules rupture the leaf epidermis and turn dark brown/black late in the season.",
        ],
        "possible_causes": [
            "Moderate temperatures (16–23°C) and high humidity or frequent dew.",
        ],
        "prevention_methods": [
            "Plant rust-resistant maize hybrids, especially for late-planted or sweet corn.",
        ],
        "treatment_guidance": [
            "Most modern field corn hybrids tolerate mild common rust; check local extension action thresholds for sweet corn.",
        ],
        "agricultural_best_practices": [
            "Plant early where appropriate and select regionally adapted resistant hybrids.",
        ],
    },
    "Northern Leaf Blight": {
        "disease_description": "A fungal disease of maize caused by Exserohilum turcicum producing large cigar-shaped lesions.",
        "pathogen_or_cause": "Fungal pathogen surviving on corn debris and spreading by rain splash and wind.",
        "symptoms": [
            "Long, elliptical grayish-green to tan 'cigar-shaped' lesions (2.5–15 cm long) parallel to leaf margins.",
        ],
        "possible_causes": [
            "Moderate temperatures with heavy dew or frequent rain and continuous corn residue.",
        ],
        "prevention_methods": [
            "Plant hybrids with strong Northern Corn Leaf Blight resistance.",
            "Rotate crops and incorporate or manage infested residue.",
        ],
        "treatment_guidance": [
            "Scout ear leaves prior to and at tasseling; follow extension economic threshold guidance.",
        ],
        "agricultural_best_practices": [
            "Use multi-gene resistant hybrids and crop rotation.",
        ],
    },
    "Esca (Black Measles)": {
        "disease_description": "A complex fungal grapevine trunk disease causing characteristic 'tiger-stripe' foliar symptoms.",
        "pathogen_or_cause": "Wood-colonizing fungal complex (Phaeomoniella, Phaeoacremonium, Fomitiporia spp.) entering through pruning wounds.",
        "symptoms": [
            "Interveinal chlorotic and reddish-brown necrotic stripes ('tiger-stripe' pattern) on leaves.",
            "Dark spotting ('measles') on berries and potential shoot dieback.",
        ],
        "possible_causes": [
            "Infection of pruning wounds during wet weather in mature vineyards.",
        ],
        "prevention_methods": [
            "Prune during dry weather and protect large pruning cuts per vineyard extension practices.",
            "Remove dead wood and avoid using infected propagation material.",
        ],
        "treatment_guidance": [
            "Mark affected vines for trunk renewal/remedial surgery or removal if severely declined.",
            "Sanitize pruning shears between vines.",
        ],
        "agricultural_best_practices": [
            "Adopt double-pruning or late-winter dry-weather pruning protocols.",
        ],
    },
    "Isariopsis Leaf Spot (Leaf Blight)": {
        "disease_description": "A late-season fungal foliar blight of grapevine caused by Pseudocercospora vitis.",
        "pathogen_or_cause": "Fungal pathogen overwintering in fallen grape leaves.",
        "symptoms": [
            "Irregular dark brown to reddish-brown angular lesions, often bordered by yellow halos and coalescing near leaf margins.",
        ],
        "possible_causes": [
            "Warm, humid conditions and dense unpruned canopies.",
        ],
        "prevention_methods": [
            "Improve trellis airflow via shoot positioning and leaf pulling around fruit zones.",
            "Remove fallen leaf litter after harvest.",
        ],
        "treatment_guidance": [
            "Practice canopy management and consult local viticulture extension programs if defoliation threatens vine vigor.",
        ],
        "agricultural_best_practices": [
            "Maintain clean vineyard floors and balanced canopy density.",
        ],
    },
    "Huanglongbing (Citrus Greening)": {
        "disease_description": "A severe systemic bacterial disease of citrus caused by Candidatus Liberibacter spp. and spread by the Asian citrus psyllid.",
        "pathogen_or_cause": "Phloem-limited bacterium transmitted by psyllid vectors and infected budwood.",
        "symptoms": [
            "Asymmetrical blotchy yellow mottling across leaves (unlike symmetrical nutrient deficiencies).",
            "Twig dieback, stunted lopsided bitter fruit, and premature fruit drop.",
        ],
        "possible_causes": [
            "Feeding by infected Asian citrus psyllids or grafting with infected propagation material.",
        ],
        "prevention_methods": [
            "Source certified disease-free nursery stock strictly from protected nurseries.",
            "Monitor and manage Asian citrus psyllids with area-wide extension coordination.",
        ],
        "treatment_guidance": [
            "There is currently no field cure for Huanglongbing; report suspected cases to local agricultural quarantine/extension authorities immediately.",
            "Remove confirmed infected trees per regional regulatory guidelines to protect surrounding groves.",
        ],
        "agricultural_best_practices": [
            "Never transport uncertified citrus cuttings or plants across regions.",
        ],
    },
    "Leaf Scorch": {
        "disease_description": "A common fungal foliar disease of strawberry caused by Diplocarpon earlianum.",
        "pathogen_or_cause": "Fungal pathogen overwintering in living and dead strawberry leaves.",
        "symptoms": [
            "Numerous small irregular purplish-red spots that coalesce, giving leaves a scorched or burned appearance.",
            "Leaves dry up, curl upward, and die prematurely.",
        ],
        "possible_causes": [
            "Frequent rain or overhead irrigation splashing spores in dense beds.",
        ],
        "prevention_methods": [
            "Plant resistant strawberry cultivars and certified clean runners.",
            "Space plants well, control weeds, and use drip irrigation.",
        ],
        "treatment_guidance": [
            "Remove heavily infected leaves after harvest (renovation) and dispose of old foliage.",
            "Follow local berry extension recommendations for post-renovation sanitation.",
        ],
        "agricultural_best_practices": [
            "Renew beds periodically and avoid excessive overhead watering.",
        ],
    },
}


# Canonical mapping from all 38 PlantVillage labels to (plant_species, disease_name, is_healthy)
PLANTVILLAGE_CLASS_MAP: Dict[str, Dict[str, Any]] = {
    "Apple Scab": {"plant_species": "Apple", "disease_name": "Apple Scab", "is_healthy": False},
    "Apple with Black Rot": {"plant_species": "Apple", "disease_name": "Black Rot", "is_healthy": False},
    "Cedar Apple Rust": {"plant_species": "Apple", "disease_name": "Cedar Apple Rust", "is_healthy": False},
    "Healthy Apple": {"plant_species": "Apple", "disease_name": "Healthy", "is_healthy": True},
    "Healthy Blueberry Plant": {"plant_species": "Blueberry", "disease_name": "Healthy", "is_healthy": True},
    "Cherry with Powdery Mildew": {"plant_species": "Cherry", "disease_name": "Powdery Mildew", "is_healthy": False},
    "Healthy Cherry Plant": {"plant_species": "Cherry", "disease_name": "Healthy", "is_healthy": True},
    "Corn (Maize) with Cercospora and Gray Leaf Spot": {"plant_species": "Corn (Maize)", "disease_name": "Cercospora / Gray Leaf Spot", "is_healthy": False},
    "Corn (Maize) with Common Rust": {"plant_species": "Corn (Maize)", "disease_name": "Common Rust", "is_healthy": False},
    "Corn (Maize) with Northern Leaf Blight": {"plant_species": "Corn (Maize)", "disease_name": "Northern Leaf Blight", "is_healthy": False},
    "Healthy Corn (Maize) Plant": {"plant_species": "Corn (Maize)", "disease_name": "Healthy", "is_healthy": True},
    "Grape with Black Rot": {"plant_species": "Grape", "disease_name": "Black Rot", "is_healthy": False},
    "Grape with Esca (Black Measles)": {"plant_species": "Grape", "disease_name": "Esca (Black Measles)", "is_healthy": False},
    "Grape with Isariopsis Leaf Spot": {"plant_species": "Grape", "disease_name": "Isariopsis Leaf Spot (Leaf Blight)", "is_healthy": False},
    "Healthy Grape Plant": {"plant_species": "Grape", "disease_name": "Healthy", "is_healthy": True},
    "Orange with Citrus Greening": {"plant_species": "Orange (Citrus)", "disease_name": "Huanglongbing (Citrus Greening)", "is_healthy": False},
    "Peach with Bacterial Spot": {"plant_species": "Peach", "disease_name": "Bacterial Spot", "is_healthy": False},
    "Healthy Peach Plant": {"plant_species": "Peach", "disease_name": "Healthy", "is_healthy": True},
    "Bell Pepper with Bacterial Spot": {"plant_species": "Bell Pepper", "disease_name": "Bacterial Spot", "is_healthy": False},
    "Healthy Bell Pepper Plant": {"plant_species": "Bell Pepper", "disease_name": "Healthy", "is_healthy": True},
    "Potato with Early Blight": {"plant_species": "Potato", "disease_name": "Early Blight", "is_healthy": False},
    "Potato with Late Blight": {"plant_species": "Potato", "disease_name": "Late Blight", "is_healthy": False},
    "Healthy Potato Plant": {"plant_species": "Potato", "disease_name": "Healthy", "is_healthy": True},
    "Healthy Raspberry Plant": {"plant_species": "Raspberry", "disease_name": "Healthy", "is_healthy": True},
    "Healthy Soybean Plant": {"plant_species": "Soybean", "disease_name": "Healthy", "is_healthy": True},
    "Squash with Powdery Mildew": {"plant_species": "Squash", "disease_name": "Powdery Mildew", "is_healthy": False},
    "Strawberry with Leaf Scorch": {"plant_species": "Strawberry", "disease_name": "Leaf Scorch", "is_healthy": False},
    "Healthy Strawberry Plant": {"plant_species": "Strawberry", "disease_name": "Healthy", "is_healthy": True},
    "Tomato with Bacterial Spot": {"plant_species": "Tomato", "disease_name": "Bacterial Spot", "is_healthy": False},
    "Tomato with Early Blight": {"plant_species": "Tomato", "disease_name": "Early Blight", "is_healthy": False},
    "Tomato with Late Blight": {"plant_species": "Tomato", "disease_name": "Late Blight", "is_healthy": False},
    "Tomato with Leaf Mold": {"plant_species": "Tomato", "disease_name": "Leaf Mold", "is_healthy": False},
    "Tomato with Septoria Leaf Spot": {"plant_species": "Tomato", "disease_name": "Septoria Leaf Spot", "is_healthy": False},
    "Tomato with Spider Mites or Two-spotted Spider Mite": {"plant_species": "Tomato", "disease_name": "Spider Mites (Two-Spotted Spider Mite)", "is_healthy": False},
    "Tomato with Target Spot": {"plant_species": "Tomato", "disease_name": "Target Spot", "is_healthy": False},
    "Tomato Yellow Leaf Curl Virus": {"plant_species": "Tomato", "disease_name": "Tomato Yellow Leaf Curl Virus", "is_healthy": False},
    "Tomato Mosaic Virus": {"plant_species": "Tomato", "disease_name": "Tomato Mosaic Virus", "is_healthy": False},
    "Healthy Tomato Plant": {"plant_species": "Tomato", "disease_name": "Healthy", "is_healthy": True},
}


def parse_plant_disease_label(raw_label: str) -> Dict[str, Any]:
    """Map a PlantVillage raw class label to structured plant species, disease name, and health status."""
    if raw_label in PLANTVILLAGE_CLASS_MAP:
        return dict(PLANTVILLAGE_CLASS_MAP[raw_label])
    if "___" in raw_label:
        crop, cond = raw_label.split("___", 1)
        crop_clean = crop.replace("_", " ").strip()
        cond_clean = cond.replace("_", " ").strip()
        is_healthy = cond_clean.lower() == "healthy"
        return {
            "plant_species": crop_clean,
            "disease_name": "Healthy" if is_healthy else cond_clean,
            "is_healthy": is_healthy,
        }
    return {
        "plant_species": "Unknown Crop",
        "disease_name": raw_label,
        "is_healthy": "healthy" in raw_label.lower(),
    }


def get_disease_recommendations(
    plant_species: str,
    disease_name: str,
    is_healthy: bool = False,
) -> Dict[str, Any]:
    """Return structured, verified agricultural guidance for a predicted crop & disease."""
    profile_key = "Healthy" if is_healthy else disease_name
    profile = _DISEASE_PROFILES.get(profile_key)

    if profile is None:
        return {
            "plant_species": plant_species,
            "disease_name": disease_name,
            "is_healthy": is_healthy,
            "disease_description": f"Detected condition '{disease_name}' on {plant_species}.",
            "pathogen_or_cause": "Refer to local plant diagnostic clinic for laboratory confirmation.",
            "symptoms": ["Visible foliar abnormalities matching the predicted condition."],
            "possible_causes": ["Environmental stress or biotic pathogen pressure."],
            "prevention_methods": [
                "Use certified disease-free planting material and practice crop rotation.",
                "Avoid overhead watering and maintain good canopy airflow.",
            ],
            "treatment_guidance": [
                "Remove severely affected foliage and consult your local agricultural extension service.",
            ],
            "agricultural_best_practices": [
                "Scout fields regularly and sanitize tools between plots.",
            ],
            "references": AGRICULTURAL_REFERENCES,
            "disclaimer": EDUCATIONAL_DISCLAIMER,
        }

    return {
        "plant_species": plant_species,
        "disease_name": disease_name,
        "is_healthy": is_healthy,
        "disease_description": profile["disease_description"],
        "pathogen_or_cause": profile["pathogen_or_cause"],
        "symptoms": list(profile["symptoms"]),
        "possible_causes": list(profile["possible_causes"]),
        "prevention_methods": list(profile["prevention_methods"]),
        "treatment_guidance": list(profile["treatment_guidance"]),
        "agricultural_best_practices": list(profile["agricultural_best_practices"]),
        "references": AGRICULTURAL_REFERENCES,
        "disclaimer": EDUCATIONAL_DISCLAIMER,
    }
