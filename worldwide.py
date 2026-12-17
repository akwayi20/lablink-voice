"""Worldwide registry: ISO 3166-1 countries + language locales.

Honest scope: every country is selectable and reachable for testing;
full agent replies exist for FULL_AGENT_LANGS only. Other languages get
browser speech recognition/TTS in that locale plus English agent replies
with a greeting phrase where we have a verified one.
"""
from __future__ import annotations

# ISO2|Name|dial code (empty = no public dial code, e.g. Antarctica)
_COUNTRIES = """AF|Afghanistan|93
AX|Aland Islands|358
AL|Albania|355
DZ|Algeria|213
AS|American Samoa|1-684
AD|Andorra|376
AO|Angola|244
AI|Anguilla|1-264
AQ|Antarctica|672
AG|Antigua and Barbuda|1-268
AR|Argentina|54
AM|Armenia|374
AW|Aruba|297
AU|Australia|61
AT|Austria|43
AZ|Azerbaijan|994
BS|Bahamas|1-242
BH|Bahrain|973
BD|Bangladesh|880
BB|Barbados|1-246
BY|Belarus|375
BE|Belgium|32
BZ|Belize|501
BJ|Benin|229
BM|Bermuda|1-441
BT|Bhutan|975
BO|Bolivia|591
BQ|Bonaire, Sint Eustatius and Saba|599
BA|Bosnia and Herzegovina|387
BW|Botswana|267
BV|Bouvet Island|
BR|Brazil|55
IO|British Indian Ocean Territory|246
BN|Brunei|673
BG|Bulgaria|359
BF|Burkina Faso|226
BI|Burundi|257
CV|Cabo Verde|238
KH|Cambodia|855
CM|Cameroon|237
CA|Canada|1
KY|Cayman Islands|1-345
CF|Central African Republic|236
TD|Chad|235
CL|Chile|56
CN|China|86
CX|Christmas Island|61
CC|Cocos (Keeling) Islands|61
CO|Colombia|57
KM|Comoros|269
CG|Congo|242
CD|Congo, Democratic Republic of the|243
CK|Cook Islands|682
CR|Costa Rica|506
CI|Cote d'Ivoire|225
HR|Croatia|385
CU|Cuba|53
CW|Curacao|599
CY|Cyprus|357
CZ|Czechia|420
DK|Denmark|45
DJ|Djibouti|253
DM|Dominica|1-767
DO|Dominican Republic|1-809
EC|Ecuador|593
EG|Egypt|20
SV|El Salvador|503
GQ|Equatorial Guinea|240
ER|Eritrea|291
EE|Estonia|372
SZ|Eswatini|268
ET|Ethiopia|251
FK|Falkland Islands|500
FO|Faroe Islands|298
FJ|Fiji|679
FI|Finland|358
FR|France|33
GF|French Guiana|594
PF|French Polynesia|689
TF|French Southern Territories|
GA|Gabon|241
GM|Gambia|220
GE|Georgia|995
DE|Germany|49
GH|Ghana|233
GI|Gibraltar|350
GR|Greece|30
GL|Greenland|299
GD|Grenada|1-473
GP|Guadeloupe|590
GU|Guam|1-671
GT|Guatemala|502
GG|Guernsey|44
GN|Guinea|224
GW|Guinea-Bissau|245
GY|Guyana|592
HT|Haiti|509
HM|Heard Island and McDonald Islands|
VA|Holy See|39
HN|Honduras|504
HK|Hong Kong|852
HU|Hungary|36
IS|Iceland|354
IN|India|91
ID|Indonesia|62
IR|Iran|98
IQ|Iraq|964
IE|Ireland|353
IM|Isle of Man|44
IL|Israel|972
IT|Italy|39
JM|Jamaica|1-876
JP|Japan|81
JE|Jersey|44
JO|Jordan|962
KZ|Kazakhstan|7
KE|Kenya|254
KI|Kiribati|686
KP|North Korea|850
KR|South Korea|82
KW|Kuwait|965
KG|Kyrgyzstan|996
LA|Laos|856
LV|Latvia|371
LB|Lebanon|961
LS|Lesotho|266
LR|Liberia|231
LY|Libya|218
LI|Liechtenstein|423
LT|Lithuania|370
LU|Luxembourg|352
MO|Macao|853
MG|Madagascar|261
MW|Malawi|265
MY|Malaysia|60
MV|Maldives|960
ML|Mali|223
MT|Malta|356
MH|Marshall Islands|692
MQ|Martinique|596
MR|Mauritania|222
MU|Mauritius|230
YT|Mayotte|262
MX|Mexico|52
FM|Micronesia|691
MD|Moldova|373
MC|Monaco|377
MN|Mongolia|976
ME|Montenegro|382
MS|Montserrat|1-664
MA|Morocco|212
MZ|Mozambique|258
MM|Myanmar|95
NA|Namibia|264
NR|Nauru|674
NP|Nepal|977
NL|Netherlands|31
NC|New Caledonia|687
NZ|New Zealand|64
NI|Nicaragua|505
NE|Niger|227
NG|Nigeria|234
NU|Niue|683
NF|Norfolk Island|672
MK|North Macedonia|389
MP|Northern Mariana Islands|1-670
NO|Norway|47
OM|Oman|968
PK|Pakistan|92
PW|Palau|680
PS|Palestine|970
PA|Panama|507
PG|Papua New Guinea|675
PY|Paraguay|595
PE|Peru|51
PH|Philippines|63
PN|Pitcairn|
PL|Poland|48
PT|Portugal|351
PR|Puerto Rico|1-787
QA|Qatar|974
RE|Reunion|262
RO|Romania|40
RU|Russia|7
RW|Rwanda|250
BL|Saint Barthelemy|590
SH|Saint Helena|290
KN|Saint Kitts and Nevis|1-869
LC|Saint Lucia|1-758
MF|Saint Martin|590
PM|Saint Pierre and Miquelon|508
VC|Saint Vincent and the Grenadines|1-784
WS|Samoa|685
SM|San Marino|378
ST|Sao Tome and Principe|239
SA|Saudi Arabia|966
SN|Senegal|221
RS|Serbia|381
SC|Seychelles|248
SL|Sierra Leone|232
SG|Singapore|65
SX|Sint Maarten|1-721
SK|Slovakia|421
SI|Slovenia|386
SB|Solomon Islands|677
SO|Somalia|252
ZA|South Africa|27
GS|South Georgia and the South Sandwich Islands|
SS|South Sudan|211
ES|Spain|34
LK|Sri Lanka|94
SD|Sudan|249
SR|Suriname|597
SJ|Svalbard and Jan Mayen|47
SE|Sweden|46
CH|Switzerland|41
SY|Syria|963
TW|Taiwan|886
TJ|Tajikistan|992
TZ|Tanzania|255
TH|Thailand|66
TL|Timor-Leste|670
TG|Togo|228
TK|Tokelau|690
TO|Tonga|676
TT|Trinidad and Tobago|1-868
TN|Tunisia|216
TR|Turkiye|90
TM|Turkmenistan|993
TC|Turks and Caicos Islands|1-649
TV|Tuvalu|688
UG|Uganda|256
UA|Ukraine|380
AE|United Arab Emirates|971
GB|United Kingdom|44
US|United States|1
UM|United States Minor Outlying Islands|
UY|Uruguay|598
UZ|Uzbekistan|998
VU|Vanuatu|678
VE|Venezuela|58
VN|Vietnam|84
VG|Virgin Islands, British|1-284
VI|Virgin Islands, U.S.|1-340
WF|Wallis and Futuna|681
EH|Western Sahara|212
YE|Yemen|967
ZM|Zambia|260
ZW|Zimbabwe|263"""

# Well-known emergency numbers only; absent = generic wording, never invented.
EMERGENCY = {
 "US":"911","CA":"911","MX":"911","AR":"911","PH":"911","GB":"999","IE":"999",
 "AU":"000","NZ":"111","IN":"112","NG":"112","GH":"112","KE":"999","ZA":"112",
 "TZ":"112","TR":"112","PL":"112","UA":"112","RU":"112","FR":"112","DE":"112",
 "ES":"112","IT":"112","PT":"112","NL":"112","BE":"112","AT":"112","CH":"112",
 "SE":"112","NO":"112","DK":"112","FI":"112","GR":"112","CZ":"112","RO":"112",
 "HU":"112","BG":"112","HR":"112","SK":"112","SI":"112","LT":"112","LV":"112",
 "EE":"112","LU":"112","MT":"112","CY":"112","IS":"112","JP":"119","KR":"119",
 "TW":"119","CN":"120 (medical)","BR":"192 (ambulance)","CL":"131 (ambulance)",
 "PE":"106 (ambulance)","CO":"123","EG":"123 (ambulance)","IL":"101 (ambulance)",
 "AE":"998 (ambulance)","SA":"997 (ambulance)","SG":"995 (ambulance)",
 "MY":"999","HK":"999","TH":"1669 (medical)","VN":"115 (medical)",
 "ID":"118 (ambulance)",
}
_DATE_FMT = {"US":"MM/DD/YYYY","JP":"YYYY-MM-DD","CN":"YYYY-MM-DD","KR":"YYYY-MM-DD",
             "TW":"YYYY-MM-DD","HU":"YYYY-MM-DD","LT":"YYYY-MM-DD","SE":"YYYY-MM-DD"}

def _countries():
    out = []
    for line in _COUNTRIES.strip().splitlines():
        iso, name, dial = line.split("|")
        out.append({"iso2": iso, "name": name, "dial_code": ("+" + dial) if dial else "",
                    "emergency": EMERGENCY.get(iso, ""),
                    "date_format": _DATE_FMT.get(iso, "DD/MM/YYYY")})
    return out

COUNTRIES = _countries()
COUNTRY_BY_ISO = {c["iso2"]: c for c in COUNTRIES}

# code|name|browser locale|rtl
_LANGS = """en|English|en-US|
en-gb|English (UK)|en-GB|
fr|Francais (French)|fr-FR|
es|Espanol (Spanish)|es-ES|
es-mx|Espanol (Mexico)|es-MX|
pt|Portugues (Portuguese)|pt-PT|
pt-br|Portugues (Brasil)|pt-BR|
de|Deutsch (German)|de-DE|
it|Italiano (Italian)|it-IT|
nl|Nederlands (Dutch)|nl-NL|
ar|Arabic|ar-SA|rtl
ar-eg|Arabic (Egypt)|ar-EG|rtl
sw|Kiswahili (Swahili)|sw-KE|
ha|Hausa|ha-NG|
yo|Yoruba|yo-NG|
ig|Igbo|ig-NG|
am|Amharic|am-ET|
zh|Chinese (Simplified)|zh-CN|
zh-tw|Chinese (Traditional)|zh-TW|
hi|Hindi|hi-IN|
ur|Urdu|ur-PK|rtl
bn|Bengali|bn-BD|
ru|Russian|ru-RU|
ja|Japanese|ja-JP|
ko|Korean|ko-KR|
tr|Turkish|tr-TR|
fa|Persian (Farsi)|fa-IR|rtl
ps|Pashto|ps-AF|rtl
so|Somali|so-SO|
zu|isiZulu|zu-ZA|
xh|isiXhosa|xh-ZA|
af|Afrikaans|af-ZA|
id|Bahasa Indonesia|id-ID|
ms|Bahasa Melayu (Malay)|ms-MY|
vi|Vietnamese|vi-VN|
th|Thai|th-TH|
pl|Polish|pl-PL|
uk|Ukrainian|uk-UA|
el|Greek|el-GR|
he|Hebrew|he-IL|rtl
cs|Czech|cs-CZ|
da|Danish|da-DK|
fi|Finnish|fi-FI|
nb|Norwegian|nb-NO|
sv|Swedish|sv-SE|
ro|Romanian|ro-RO|
hu|Hungarian|hu-HU|
bg|Bulgarian|bg-BG|
hr|Croatian|hr-HR|
sk|Slovak|sk-SK|
sl|Slovenian|sl-SI|
sr|Serbian|sr-RS|
lt|Lithuanian|lt-LT|
lv|Latvian|lv-LV|
et|Estonian|et-EE|
ca|Catala (Catalan)|ca-ES|
eu|Euskara (Basque)|eu-ES|
gl|Galego (Galician)|gl-ES|
fil|Filipino|fil-PH|
ta|Tamil|ta-IN|
te|Telugu|te-IN|
mr|Marathi|mr-IN|
gu|Gujarati|gu-IN|
kn|Kannada|kn-IN|
ml|Malayalam|ml-IN|
pa|Punjabi|pa-IN|
ne|Nepali|ne-NP|
si|Sinhala|si-LK|
km|Khmer|km-KH|
lo|Lao|lo-LA|
my|Burmese|my-MM|
ka|Georgian|ka-GE|
az|Azerbaijani|az-AZ|
kk|Kazakh|kk-KZ|
uz|Uzbek|uz-UZ|
mn|Mongolian|mn-MN|
sq|Albanian|sq-AL|
hy|Armenian|hy-AM|
mk|Macedonian|mk-MK|
bs|Bosnian|bs-BA|
mt|Maltese|mt-MT|
ga|Irish|ga-IE|
cy|Welsh|cy-GB|
is|Icelandic|is-IS|
pcm|Cameroonian Pidgin|en-NG|"""

FULL_AGENT_LANGS = ("en", "fr", "es", "pt", "ar", "sw", "ha", "de", "it", "zh", "hi", "pcm")

def _languages():
    out = []
    for line in _LANGS.strip().splitlines():
        code, name, locale, rtl = (line.split("|") + [""])[:4]
        base = code.split("-")[0]
        out.append({"code": code, "name": name, "locale": locale,
                    "rtl": rtl == "rtl", "full_agent": base in FULL_AGENT_LANGS or code in FULL_AGENT_LANGS})
    return out

LANGUAGES = _languages()
LANG_BY_CODE = {l["code"]: l for l in LANGUAGES}

# Verified hello phrases for non-full languages (greeting only, then English agent).
HELLO = {
 "yo": "Bawo ni", "ig": "Ndewo", "am": "Selam", "ur": "Assalamu alaikum",
 "bn": "Nomoskar", "ru": "Zdravstvuyte", "ja": "Konnichiwa", "ko": "Annyeonghaseyo",
 "tr": "Merhaba", "fa": "Salam", "so": "Salaam", "zu": "Sawubona",
 "xh": "Molo", "af": "Hallo", "id": "Halo", "ms": "Helo", "vi": "Xin chao",
 "th": "Sawasdee", "pl": "Dzien dobry", "uk": "Dobryi den", "el": "Yassas",
 "he": "Shalom", "nl": "Hallo", "sv": "Hej", "da": "Hej", "fi": "Hei",
 "nb": "Hei", "cs": "Dobry den", "ro": "Buna ziua", "hu": "Jo napot",
 "fil": "Kumusta", "ta": "Vanakkam", "te": "Namaskaram", "ne": "Namaste",
 "km": "Suosdei", "sq": "Pershendetje", "ka": "Gamarjoba", "hy": "Barev",
 "ga": "Dia duit", "cy": "Helo", "is": "Halló", "mt": "Bongu",
}

def agent_lang(code: str) -> str:
    """Map a selected language code to a full-agent language, else English."""
    c = (code or "en").lower().strip()
    if c in FULL_AGENT_LANGS:
        return c
    base = c.split("-")[0]
    return base if base in FULL_AGENT_LANGS else "en"

def locale_for(code: str) -> str:
    entry = LANG_BY_CODE.get((code or "en").lower().strip())
    return entry["locale"] if entry else "en-US"

def country_context(iso2: str) -> dict:
    return COUNTRY_BY_ISO.get((iso2 or "").upper().strip(), {})
