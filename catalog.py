"""Lab test catalog + condition preparation guides.

Safety: preparation and general information only. Never diagnosis, never
result interpretation, never reference-range interpretation of a personal
result. Turnaround times are typical ranges and vary by laboratory.
"""
from __future__ import annotations
import difflib, re, unicodedata

def _norm(text: str) -> str:
    t = unicodedata.normalize("NFKD", (text or "").lower())
    t = "".join(c for c in t if not unicodedata.combining(c))
    return re.sub(r"[^a-z0-9 ]+", " ", t).strip()

CATEGORIES = {
 "hematology": {"en":"Blood counts & hematology","fr":"Numération & hématologie","es":"Hematología","pt":"Hematologia","ar":"أمراض الدم","sw":"Damu na hematolojia","ha":"Jini","de":"Hämatologie","it":"Ematologia","zh":"血液学","hi":"रक्त विज्ञान","pcm":"Blood test dem"},
 "chemistry": {"en":"Chemistry (kidney, liver, sugar, salts)","fr":"Biochimie (rein, foie, sucre, sels)","es":"Química (riñón, hígado, azúcar)","pt":"Química (rim, fígado, açúcar)","ar":"الكيمياء (الكلى والكبد والسكر)","sw":"Kemia (figo, ini, sukari)","ha":"Kimiyya (koda, hanta, sukari)","de":"Chemie (Niere, Leber, Zucker)","it":"Chimica (rene, fegato, zucchero)","zh":"生化（肾、肝、血糖）","hi":"रसायन (गुर्दा, यकृत, शर्करा)","pcm":"Chemistry test dem"},
 "infection": {"en":"Infections","fr":"Infections","es":"Infecciones","pt":"Infeções","ar":"العدوى","sw":"Maambukizi","ha":"Cututtuka masu yaduwa","de":"Infektionen","it":"Infezioni","zh":"感染","hi":"संक्रमण","pcm":"Infection test dem"},
 "hormones": {"en":"Hormones & fertility","fr":"Hormones & fertilité","es":"Hormonas y fertilidad","pt":"Hormonas e fertilidade","ar":"الهرمونات والخصوبة","sw":"Homoni na uzazi","ha":"Hormones da haihuwa","de":"Hormone & Fruchtbarkeit","it":"Ormoni e fertilità","zh":"激素与生育","hi":"हार्मोन और प्रजनन","pcm":"Hormone test dem"},
 "vitamins": {"en":"Vitamins & iron","fr":"Vitamines & fer","es":"Vitaminas y hierro","pt":"Vitaminas e ferro","ar":"الفيتامينات والحديد","sw":"Vitamini na chuma","ha":"Bitamin da baƙin ƙarfe","de":"Vitamine & Eisen","it":"Vitamine e ferro","zh":"维生素与铁","hi":"विटामिन और आयरन","pcm":"Vitamin test dem"},
 "cardiac": {"en":"Heart markers","fr":"Marqueurs cardiaques","es":"Marcadores cardíacos","pt":"Marcadores cardíacos","ar":"علامات القلب","sw":"Vipimo vya moyo","ha":"Gwajin zuciya","de":"Herzmarker","it":"Marcatori cardiaci","zh":"心脏标志物","hi":"हृदय मार्कर","pcm":"Heart test dem"},
 "cancer": {"en":"Cancer markers (preparation only)","fr":"Marqueurs tumoraux (préparation uniquement)","es":"Marcadores tumorales (solo preparación)","pt":"Marcadores tumorais (só preparação)","ar":"علامات الأورام (التحضير فقط)","sw":"Vipimo vya saratani (maandalizi tu)","ha":"Gwajin daji (shiri kawai)","de":"Tumormarker (nur Vorbereitung)","it":"Marcatori tumorali (solo preparazione)","zh":"肿瘤标志物（仅准备说明）","hi":"कैंसर मार्कर (केवल तैयारी)","pcm":"Cancer marker test dem"},
 "urine_stool": {"en":"Urine & stool","fr":"Urine & selles","es":"Orina y heces","pt":"Urina e fezes","ar":"البول والبراز","sw":"Mkojo na kinyesi","ha":"Fitsari da kashi","de":"Urin & Stuhl","it":"Urine e feci","zh":"尿液与粪便","hi":"मूत्र और मल","pcm":"Urine and stool test dem"},
 "coagulation": {"en":"Clotting (coagulation)","fr":"Coagulation","es":"Coagulación","pt":"Coagulação","ar":"التخثر","sw":"Kuganda kwa damu","ha":"Daskarewar jini","de":"Gerinnung","it":"Coagulazione","zh":"凝血","hi":"रक्त जमाव","pcm":"Blood clotting test dem"},
 "microbiology": {"en":"Cultures & swabs","fr":"Cultures & prélèvements","es":"Cultivos e hisopos","pt":"Culturas e zaragatoas","ar":"المزارع والمسحات","sw":"Vipimo vya bakteria","ha":"Gwaje-gwajen kwayoyin cuta","de":"Kulturen & Abstriche","it":"Colture e tamponi","zh":"培养与拭子","hi":"कल्चर और स्वैब","pcm":"Culture test dem"},
 "screening": {"en":"Screening & other","fr":"Dépistage & autres","es":"Cribado y otros","pt":"Rastreio e outros","ar":"الفحص وغيره","sw":"Uchunguzi na mengine","ha":"Bincike da sauransu","de":"Screening & Sonstiges","it":"Screening e altro","zh":"筛查与其他","hi":"स्क्रीनिंग और अन्य","pcm":"Screening test dem"},
}

# Preparation templates, localized in the 12 full-agent languages.
PREP = {
 "nofast": {"en":"No fasting needed.","fr":"Aucun jeûne nécessaire.","es":"No necesita ayunar.","pt":"Não precisa de jejum.","ar":"لا حاجة للصيام.","sw":"Huhitaji kufunga.","ha":"Ba a bukatar azumi.","de":"Kein Fasten nötig.","it":"Nessun digiuno necessario.","zh":"无需禁食。","hi":"उपवास आवश्यक नहीं है।","pcm":"No need to fast."},
 "fast8": {"en":"Fast 8 to 12 hours beforehand; plain water is allowed.","fr":"Jeûne de 8 à 12 heures ; eau plate autorisée.","es":"Ayune de 8 a 12 horas; puede beber agua.","pt":"Jejum de 8 a 12 horas; pode beber água.","ar":"صيام من 8 إلى 12 ساعة؛ الماء مسموح.","sw":"Funga kwa saa 8 hadi 12; maji yanaruhusiwa.","ha":"Azumi sa'o'i 8 zuwa 12; ruwa ya halatta.","de":"8 bis 12 Stunden fasten; Wasser ist erlaubt.","it":"Digiuno da 8 a 12 ore; acqua consentita.","zh":"提前禁食8到12小时；可以喝水。","hi":"8 से 12 घंटे उपवास रखें; सादा पानी पी सकते हैं।","pcm":"No chop 8 to 12 hours before; plain water dey allowed."},
 "fast12": {"en":"Fast 9 to 12 hours, water only, no alcohol for 24 hours.","fr":"Jeûne de 9 à 12 heures, eau uniquement, pas d'alcool pendant 24 heures.","es":"Ayune de 9 a 12 horas, solo agua, sin alcohol durante 24 horas.","pt":"Jejum de 9 a 12 horas, só água, sem álcool durante 24 horas.","ar":"صيام من 9 إلى 12 ساعة، ماء فقط، لا كحول لمدة 24 ساعة.","sw":"Funga kwa saa 9 hadi 12, maji tu, hakuna pombe kwa saa 24.","ha":"Azumi sa'o'i 9 zuwa 12, ruwa kawai, babu giya na sa'o'i 24.","de":"9 bis 12 Stunden fasten, nur Wasser, 24 Stunden kein Alkohol.","it":"Digiuno da 9 a 12 ore, solo acqua, niente alcol per 24 ore.","zh":"禁食9到12小时，只喝水，24小时内不饮酒。","hi":"9 से 12 घंटे उपवास, केवल पानी, 24 घंटे शराब नहीं।","pcm":"No chop 9 to 12 hours, water only, no alcohol for 24 hours."},
 "urine": {"en":"Use the sterile container from the laboratory, collect a mid-stream sample, label name and time, bring within one hour.","fr":"Utilisez le récipient stérile du laboratoire, recueillez à mi-jet, étiquetez nom et heure, apportez dans l'heure.","es":"Use el recipiente estéril, recoja a mitad de chorro, etiquete nombre y hora, tráigalo en una hora.","pt":"Use o recipiente estéril, recolha a meio do jato, rotule nome e hora, traga dentro de uma hora.","ar":"استخدم العبوة المعقمة، اجمع من منتصف التبول، ضع الاسم والوقت، وأحضرها خلال ساعة.","sw":"Tumia chombo safi, kusanya katikati ya mkojo, weka jina na muda, leta ndani ya saa moja.","ha":"Ka yi amfani da kwando mai tsabta, ka tara tsakiyar fitsari, ka rubuta suna da lokaci, ka kawo cikin sa'a daya.","de":"Sterilen Behälter verwenden, Mittelstrahlprobe sammeln, Name und Uhrzeit beschriften, innerhalb einer Stunde bringen.","it":"Usare contenitore sterile, campione a metà getto, etichettare nome e ora, portare entro un'ora.","zh":"使用无菌容器，留取中段尿，标注姓名和时间，一小时内送达。","hi":"sterile कंटेनर उपयोग करें, मध्य-धारा नमूना लें, नाम और समय लिखें, एक घंटे के भीतर लाएं।","pcm":"Use sterile container, collect mid-stream, label name and time, bring within one hour."},
 "stool": {"en":"Collect a small stool sample in the clean container provided; avoid urine or toilet water mixing; bring the same day.","fr":"Recueillez un petit échantillon de selles dans le récipient fourni ; évitez urine et eau des toilettes ; apportez le jour même.","es":"Recoja una pequeña muestra de heces en el recipiente; evite orina o agua del inodoro; tráigala el mismo día.","pt":"Recolha pequena amostra de fezes no recipiente; evite urina ou água da sanita; traga no mesmo dia.","ar":"اجمع عينة صغيرة من البراز في العبوة؛ تجنب اختلاط البول أو ماء المرحاض؛ أحضرها في نفس اليوم.","sw":"Kusanya sampuli ndogo ya kinyesi kwenye chombo; epuka mkojo au maji ya choo; leta siku hiyo hiyo.","ha":"Ka tara karamin samfurin kashi a kwando; ka guji fitsari ko ruwan bayan gida; ka kawo a rana guda.","de":"Kleine Stuhlprobe in den Behälter geben; Urin und Toilettenwasser vermeiden; am selben Tag bringen.","it":"Piccolo campione di feci nel contenitore; evitare urine o acqua del WC; portare lo stesso giorno.","zh":"将少量粪便放入容器；避免混入尿液或厕所水；当天送达。","hi":"छोटा मल नमूना कंटेनर में लें; मूत्र या शौचालय का पानी न मिलाएं; उसी दिन लाएं।","pcm":"Collect small stool sample for container; no mix urine or toilet water; bring same day."},
 "swab": {"en":"A swab sample is taken at the laboratory; no special preparation unless the laboratory told you otherwise.","fr":"Le prélèvement par écouvillon se fait au laboratoire ; aucune préparation spéciale sauf indication contraire.","es":"La muestra con hisopo se toma en el laboratorio; sin preparación especial salvo indicación contraria.","pt":"A zaragatoa é feita no laboratório; sem preparação especial salvo indicação contrária.","ar":"تؤخذ المسحة في المختبر؛ لا تحضير خاص ما لم يخبرك المختبر بغير ذلك.","sw":"Sampuli ya swab inachukuliwa maabarani; hakuna maandalizi maalum isipokuwa umeelezwa vinginevyo.","ha":"Ana daukar samfurin swab a dakin gwaji; babu shiri na musamman sai idan an gaya maka akasin haka.","de":"Der Abstrich erfolgt im Labor; keine besondere Vorbereitung, sofern nicht anders angegeben.","it":"Il tampone si fa in laboratorio; nessuna preparazione speciale salvo diversa indicazione.","zh":"拭子样本在实验室采集；除非实验室另有说明，无需特殊准备。","hi":"स्वैब नमूना प्रयोगशाला में लिया जाता है; प्रयोगशाला ने अन्यथा न कहा हो तो विशेष तैयारी नहीं।","pcm":"Swab sample na for laboratory dem go take am; no special preparation unless laboratory tell you otherwise."},
 "timed": {"en":"Timing matters for this test; come at the time your doctor or the laboratory specified, and tell us all medicines you take.","fr":"L'heure compte pour cet examen ; venez à l'heure indiquée par votre médecin ou le laboratoire, et signalez vos médicaments.","es":"La hora importa; venga a la hora indicada por su médico o el laboratorio, y diga sus medicamentos.","pt":"A hora importa; venha à hora indicada pelo médico ou laboratório, e diga os seus medicamentos.","ar":"التوقيت مهم؛ تعال في الوقت الذي حدده طبيبك أو المختبر، وأخبرنا بأدويتك.","sw":"Muda ni muhimu; njoo kwa muda ulioelezwa na daktari au maabara, na tueleze dawa zako.","ha":"Lokaci yana da muhimmanci; ka zo a lokacin da likita ko dakin gwaji ya fada, ka gaya mana magungunanka.","de":"Der Zeitpunkt ist wichtig; kommen Sie zur angegebenen Zeit und nennen Sie Ihre Medikamente.","it":"L'orario conta; venga all'ora indicata dal medico o dal laboratorio e dica i suoi farmaci.","zh":"时间很重要；请按医生或实验室指定的时间前来，并告知所服药物。","hi":"समय महत्वपूर्ण है; डॉक्टर या प्रयोगशाला द्वारा बताए समय पर आएं और अपनी दवाएं बताएं।","pcm":"Time matter for dis test; come for time wey doctor or laboratory tell you, tell us your medicine dem."},
 "cycle": {"en":"Cycle day can matter; note the first day of your last period and tell the laboratory.","fr":"Le jour du cycle peut compter ; notez le premier jour de vos dernières règles et dites-le au laboratoire.","es":"El día del ciclo puede importar; anote el primer día de su última regla y dígalo al laboratorio.","pt":"O dia do ciclo pode importar; anote o primeiro dia da última menstruação e diga ao laboratório.","ar":"قد يهم يوم الدورة؛ دوّني أول يوم من آخر دورة وأخبري المختبر.","sw":"Siku ya mzunguko inaweza kuwa muhimu; andika siku ya kwanza ya hedhi yako ya mwisho na uambie maabara.","ha":"Ranar zagayowar jini na iya muhimmanci; ka rubuta ranar farko ta hailarka ta karshe ka gaya wa dakin gwaji.","de":"Der Zyklustag kann wichtig sein; notieren Sie den ersten Tag Ihrer letzten Periode.","it":"Il giorno del ciclo può contare; annoti il primo giorno dell'ultima mestruazione.","zh":"月经周期天数可能重要；请记录末次月经第一天并告知实验室。","hi":"चक्र का दिन महत्वपूर्ण हो सकता है; अंतिम मासिक धर्म का पहला दिन नोट करें और प्रयोगशाला को बताएं।","pcm":"Cycle day fit matter; write first day of your last period tell laboratory."},
 "semen": {"en":"Abstain from ejaculation for 2 to 7 days before, collect the whole sample in the sterile container, keep it warm and bring within one hour.","fr":"Abstinence de 2 à 7 jours avant, recueillez tout l'échantillon dans le récipient stérile, gardez au chaud et apportez dans l'heure.","es":"Abstinencia de 2 a 7 días, recoja toda la muestra en recipiente estéril, manténgala tibia y tráigala en una hora.","pt":"Abstinência de 2 a 7 dias, recolha toda a amostra em recipiente estéril, mantenha morna e traga dentro de uma hora.","ar":"امتنع عن القذف من يومين إلى 7 أيام، اجمع العينة كاملة في عبوة معقمة، حافظ على دفئها وأحضرها خلال ساعة.","sw":"Jiepushe na kumwaga kwa siku 2 hadi 7, kusanya sampuli yote kwenye chombo safi, iweke joto na uilete ndani ya saa moja.","ha":"Ka guji fitar maniyyi na kwana 2 zuwa 7, ka tara duk samfurin a kwando mai tsabta, ka ajiye shi da dumi ka kawo cikin sa'a daya.","de":"2 bis 7 Tage Abstinenz, ganze Probe in sterilen Behälter, warm halten und innerhalb einer Stunde bringen.","it":"Astinenza da 2 a 7 giorni, raccogliere tutto il campione in contenitore sterile, tenere al caldo e portare entro un'ora.","zh":"提前禁欲2到7天，将全部样本收集到无菌容器中，保温并在一小时内送达。","hi":"2 से 7 दिन संयम रखें, पूरा नमूना sterile कंटेनर में लें, गर्म रखें और एक घंटे के भीतर लाएं।","pcm":"No release for 2 to 7 days before, collect all sample for sterile container, keep am warm bring within one hour."},
 "pap": {"en":"Avoid intercourse, vaginal creams and douching for 48 hours before; best not during heavy bleeding.","fr":"Évitez rapports, crèmes vaginales et douches 48 heures avant ; évitez les saignements abondants.","es":"Evite relaciones, cremas vaginales y duchas 48 horas antes; mejor sin sangrado abundante.","pt":"Evite relações, cremes vaginais e duches 48 horas antes; melhor sem sangramento intenso.","ar":"تجنبي الجماع والكريمات المهبلية والغسول قبل 48 ساعة؛ الأفضل دون نزيف غزير.","sw":"Epuka tendo la ndoa, krimu za ukeni na kuosha ukeni kwa saa 48 kabla; si wakati wa kutokwa damu nyingi.","ha":"Ka guji jima'i, kirim na farji da wanke farji na sa'o'i 48 kafin; ba lokacin zubar jini mai yawa ba.","de":"48 Stunden vorher kein Geschlechtsverkehr, keine Vaginalcremes oder Spülungen; nicht bei starker Blutung.","it":"Evitare rapporti, creme vaginali e lavande 48 ore prima; meglio senza sanguinamento abbondante.","zh":"提前48小时避免性生活、阴道药膏和冲洗；最好避开大量出血时。","hi":"48 घंटे पहले संभोग, योनि क्रीम और डूश से बचें; भारी रक्तस्राव के दौरान न करें।","pcm":"No sex, vaginal cream or washing inside for 48 hours before; no do am when blood dey flow well well."},
 "culture": {"en":"Best collected before starting antibiotics; tell the laboratory about any antibiotics already taken. Do not delay urgent care to collect samples.","fr":"À prélever de préférence avant les antibiotiques ; signalez tout antibiotique déjà pris. Ne retardez pas les soins urgents.","es":"Mejor antes de antibióticos; diga si ya tomó alguno. No retrase atención urgente.","pt":"Melhor antes de antibióticos; diga se já tomou algum. Não atrase cuidados urgentes.","ar":"الأفضل قبل بدء المضادات الحيوية؛ أخبر المختبر بأي مضاد تناولته. لا تؤخر الرعاية العاجلة.","sw":"Bora kabla ya kuanza antibiotiki; eleza kama umetumia. Usicheleweshe huduma ya dharura.","ha":"Ya fi kyau kafin fara maganin kashe kwayoyin cuta; ka gaya idan ka sha. Kada ka jinkirta kulawar gaggawa.","de":"Am besten vor Antibiotika; eingenommene Antibiotika angeben. Notfallversorgung nicht verzögern.","it":"Meglio prima degli antibiotici; segnalare quelli già presi. Non ritardare cure urgenti.","zh":"最好在使用抗生素前采集；告知已服用的抗生素。不要因采集样本延误紧急治疗。","hi":"एंटीबायोटिक शुरू करने से पहले सबसे अच्छा; ली गई एंटीबायोटिक बताएं। आपातकालीन देखभाल में देरी न करें।","pcm":"Best before antibiotic start; tell laboratory if you don take antibiotic. No delay urgent care."},
 "glucose_load": {"en":"Fast 8 to 12 hours; the laboratory gives a glucose drink and takes timed blood samples, so plan to stay about 2 hours.","fr":"Jeûne de 8 à 12 heures ; le laboratoire donne une boisson glucosée et prélève à heures fixes, prévoyez environ 2 heures.","es":"Ayune 8 a 12 horas; el laboratorio da una bebida de glucosa y toma muestras programadas, planifique unas 2 horas.","pt":"Jejum de 8 a 12 horas; o laboratório dá bebida de glicose e colhe amostras programadas, planeie cerca de 2 horas.","ar":"صيام 8 إلى 12 ساعة؛ يعطيك المختبر مشروب جلوكوز ويأخذ عينات موقوتة، خطط للبقاء نحو ساعتين.","sw":"Funga saa 8 hadi 12; maabara itakupa kinywaji cha glukosi na kuchukua sampuli kwa muda, panga kukaa kama saa 2.","ha":"Azumi sa'o'i 8 zuwa 12; dakin gwaji zai ba ka abin sha na glucose ya dauki samfura a lokuta, ka shirya zama kusan sa'o'i 2.","de":"8 bis 12 Stunden fasten; Glukosedrink und zeitgesteuerte Proben im Labor, etwa 2 Stunden einplanen.","it":"Digiuno 8-12 ore; bevanda di glucosio e prelievi programmati in laboratorio, prevedere circa 2 ore.","zh":"禁食8到12小时；实验室会提供葡萄糖饮料并定时采血，请预留约2小时。","hi":"8 से 12 घंटे उपवास; प्रयोगशाला ग्लूकोज पेय देगी और समय पर नमूने लेगी, लगभग 2 घंटे का समय रखें।","pcm":"No chop 8 to 12 hours; laboratory go give glucose drink take blood for time, plan stay about 2 hours."},
 "psa": {"en":"Avoid ejaculation, vigorous cycling and prostate examination for 48 hours before if your doctor agrees; tell us about prostate medicines.","fr":"Évitez éjaculation, vélo intense et examen de la prostate 48 heures avant si votre médecin est d'accord ; signalez vos médicaments de prostate.","es":"Evite eyaculación, ciclismo vigoroso y examen de próstata 48 horas antes si su médico acepta; diga sus medicamentos.","pt":"Evite ejaculação, ciclismo vigoroso e exame da próstata 48 horas antes se o médico concordar; diga os medicamentos.","ar":"تجنب القذف وركوب الدراجة بقوة وفحص البروستاتا قبل 48 ساعة إن وافق طبيبك؛ أخبرنا بأدوية البروستاتا.","sw":"Epuka kumwaga, kuendesha baiskeli kwa nguvu na uchunguzi wa tezi dume kwa saa 48 kabla ikiwa daktari anakubali; tueleze dawa.","ha":"Ka guji fitar maniyyi, hawan keke mai karfi da duba prostate na sa'o'i 48 kafin idan likita ya yarda; ka gaya mana magunguna.","de":"48 Stunden vorher keine Ejakulation, kein intensives Radfahren, keine Prostatauntersuchung, wenn Ihr Arzt zustimmt; Medikamente angeben.","it":"Evitare eiaculazione, ciclismo intenso ed esame prostatico 48 ore prima se il medico è d'accordo; segnalare i farmaci.","zh":"如医生同意，提前48小时避免射精、剧烈骑行和前列腺检查；告知前列腺药物。","hi":"डॉक्टर सहमत हों तो 48 घंटे पहले स्खलन, ज़ोरदार साइकिल और प्रोस्टेट जांच से बचें; दवाएं बताएं।","pcm":"No release, strong cycling or prostate check for 48 hours before if doctor agree; tell us prostate medicine."},
}
TEMPLATE = {
 "en":"{name}: sample type {sample}. {prep} Typical turnaround {tat}, varies by laboratory. Bring your request form and ID.",
 "fr":"{name} : type d'échantillon {sample}. {prep} Délai habituel {tat}, variable selon le laboratoire. Apportez ordonnance et pièce d'identité.",
 "es":"{name}: tipo de muestra {sample}. {prep} Tiempo típico {tat}, varía según el laboratorio. Traiga solicitud e identificación.",
 "pt":"{name}: tipo de amostra {sample}. {prep} Prazo típico {tat}, varia por laboratório. Traga pedido e identificação.",
 "ar":"{name}: نوع العينة {sample}. {prep} الوقت المعتاد {tat}، يختلف حسب المختبر. أحضر طلب الفحص والهوية.",
 "sw":"{name}: aina ya sampuli {sample}. {prep} Muda wa kawaida {tat}, hutofautiana kwa maabara. Leta fomu ya ombi na kitambulisho.",
 "ha":"{name}: nau'in samfuri {sample}. {prep} Lokaci na yau da kullum {tat}, ya bambanta da dakin gwaji. Ka kawo fom din nema da katin shaida.",
 "de":"{name}: Probentyp {sample}. {prep} Übliche Dauer {tat}, je nach Labor verschieden. Anforderungsschein und Ausweis mitbringen.",
 "it":"{name}: tipo di campione {sample}. {prep} Tempo tipico {tat}, varia per laboratorio. Porti richiesta e documento.",
 "zh":"{name}：样本类型 {sample}。{prep} 通常需要 {tat}，因实验室而异。请携带申请单和身份证件。",
 "hi":"{name}: नमूना प्रकार {sample}। {prep} सामान्य समय {tat}, प्रयोगशाला के अनुसार भिन्न होता है। अनुरोध पत्र और पहचान पत्र लाएं।",
 "pcm":"{name}: sample type {sample}. {prep} Typical time {tat}, e fit change by laboratory. Bring request form and ID.",
}

# id|EN|FR|aliases|category|sample|prep|turnaround
_TESTS = """cbc|Full blood count (CBC/FBC)|Numération formule sanguine (NFS)|cbc,fbc,full blood count,complete blood count,nfs,hemogramme,hemogram|hematology|blood|nofast|same day
esr|ESR (erythrocyte sedimentation rate)|Vitesse de sédimentation (VS)|esr,sed rate,vs,vitesse de sedimentation|hematology|blood|nofast|same day
blood_group|Blood group and Rh|Groupe sanguin et Rhésus|blood group,blood type,groupe sanguin,rhesus|hematology|blood|nofast|same day
sickle|Hemoglobin electrophoresis (sickle cell)|Électrophorèse de l'hémoglobine (drépanocytose)|sickle,sickle cell,electrophoresis,drepanocytose,hemoglobin electrophoresis|hematology|blood|nofast|1-3 days
retic|Reticulocyte count|Réticulocytes|reticulocyte,reticulocytes|hematology|blood|nofast|same day
smear|Peripheral blood smear|Frottis sanguin|blood smear,peripheral smear,frottis sanguin|hematology|blood|nofast|same day
g6pd|G6PD test|Dosage G6PD|g6pd|hematology|blood|nofast|1-3 days
glucose_fast|Fasting blood glucose|Glycémie à jeun|fasting glucose,blood sugar,glycemie,fbs|chemistry|blood|fast8|same day
glucose_random|Random blood glucose|Glycémie aléatoire|random glucose,rbs,blood sugar test|chemistry|blood|nofast|same day
hba1c|HbA1c (glycated hemoglobin)|HbA1c (hémoglobine glyquée)|hba1c,a1c,glycated hemoglobin,hemoglobine glyquee|chemistry|blood|nofast|same day to 1 day
ogtt|Oral glucose tolerance test (OGTT)|Hyperglycémie provoquée (HGPO)|ogtt,glucose tolerance,hgpo|chemistry|blood|glucose_load|same day
kidney|Kidney function (urea, creatinine, eGFR)|Fonction rénale (urée, créatinine)|kidney,renal,creatinine,urea,fonction renale,uree|chemistry|blood|nofast|same day
electrolytes|Electrolytes (sodium, potassium, chloride)|Ionogramme (sodium, potassium, chlore)|electrolytes,sodium,potassium,ionogramme|chemistry|blood|nofast|same day
calcium|Calcium|Calcémie|calcium,calcemie|chemistry|blood|nofast|same day
magnesium|Magnesium|Magnésium|magnesium|chemistry|blood|nofast|same day
phosphate|Phosphate|Phosphore|phosphate,phosphorus,phosphore|chemistry|blood|nofast|same day
lft|Liver function tests (LFT)|Bilan hépatique|liver,lft,hepatic,bilan hepatique,transaminases,alt,ast|chemistry|blood|nofast|same day
bilirubin|Bilirubin|Bilirubine|bilirubin,bilirubine|chemistry|blood|nofast|same day
albumin|Albumin|Albumine|albumin,albumine|chemistry|blood|nofast|same day
lipids|Lipid profile (cholesterol)|Bilan lipidique (cholestérol)|lipid,cholesterol,bilan lipidique,triglycerides,hdl,ldl|chemistry|blood|fast12|same day
uric|Uric acid|Acide urique|uric acid,acide urique,gout|chemistry|blood|nofast|same day
amylase|Amylase|Amylase|amylase|chemistry|blood|nofast|same day
lipase|Lipase|Lipase|lipase|chemistry|blood|nofast|same day
ldh|LDH|Lactate déshydrogénase (LDH)|ldh|chemistry|blood|nofast|same day
malaria_rdt|Malaria rapid test (RDT)|Test rapide paludisme (TDR)|malaria,malaria rdt,tdr,paludisme,rapid malaria|infection|blood|nofast|same day
malaria_micro|Malaria microscopy (thick film)|Goutte épaisse paludisme|malaria microscopy,thick film,goutte epaisse,parasite density|infection|blood|nofast|same day
hiv|HIV test|Test VIH|hiv,vih,aids,sida|infection|blood|nofast|same day
hepb|Hepatitis B surface antigen (HBsAg)|Antigène HBs (hépatite B)|hepatitis b,hbsag,hepatite b|infection|blood|nofast|same day to 1 day
hepc|Hepatitis C antibody|Anticorps hépatite C|hepatitis c,anti hcv,hepatite c|infection|blood|nofast|same day to 1 day
syphilis|Syphilis test (VDRL/TPHA)|Test syphilis (VDRL/TPHA)|syphilis,vdrl,tpha|infection|blood|nofast|same day
tb_genexpert|TB GeneXpert|GeneXpert tuberculose|genexpert,tb,tuberculosis,tuberculose,xpert|infection|sputum|swab|same day to 1 day
tb_afb|TB sputum microscopy (AFB)|Bacilloscopie tuberculose|afb,sputum tb,bacilloscopie|infection|sputum|swab|1-2 days
typhoid_widal|Typhoid Widal test|Test de Widal (typhoïde)|widal,typhoid,typhoide|infection|blood|nofast|same day
dengue|Dengue NS1 antigen|Antigène NS1 dengue|dengue,ns1|infection|blood|nofast|same day
covid_pcr|COVID-19 PCR|PCR COVID-19|covid pcr,coronavirus pcr|infection|nasal swab|swab|same day to 1 day
covid_ag|COVID-19 antigen test|Test antigénique COVID-19|covid antigen,antigen covid|infection|nasal swab|swab|same day
flu|Influenza A/B test|Test grippe A/B|influenza,flu,grippe|infection|nasal swab|swab|same day
rsv|RSV test|Test VRS|rsv,vrs,respiratory syncytial|infection|nasal swab|swab|same day
chlamydia|Chlamydia test|Test chlamydia|chlamydia|infection|urine or swab|swab|1-3 days
gonorrhea|Gonorrhea test|Test gonocoque|gonorrhea,gonorrhoea,gonocoque|infection|urine or swab|swab|1-3 days
hpylori|H. pylori test|Test Helicobacter pylori|h pylori,helicobacter|infection|stool or blood|stool|same day to 1 day
brucella|Brucella test|Test brucellose|brucella,brucellosis,brucellose|infection|blood|nofast|1-2 days
aso|ASO titer|Antistreptolysine O (ASLO)|aso,aslo,antistreptolysin|infection|blood|nofast|same day
tsh|TSH (thyroid)|TSH (thyroïde)|tsh,thyroid,thyroide|hormones|blood|nofast|same day to 1 day
ft4|Free T4|T4 libre|free t4,t4 libre,ft4|hormones|blood|nofast|same day to 1 day
ft3|Free T3|T3 libre|free t3,t3 libre,ft3|hormones|blood|nofast|same day to 1 day
prolactin|Prolactin|Prolactine|prolactin,prolactine|hormones|blood|cycle|1-2 days
testosterone|Testosterone|Testostérone|testosterone|hormones|blood|timed|1-2 days
estradiol|Estradiol|Œstradiol|estradiol,oestradiol|hormones|blood|cycle|1-2 days
progesterone|Progesterone|Progestérone|progesterone|hormones|blood|cycle|1-2 days
lh|LH (luteinizing hormone)|LH|lh,luteinizing|hormones|blood|cycle|1-2 days
fsh|FSH|FSH|fsh,follicle stimulating|hormones|blood|cycle|1-2 days
cortisol|Cortisol|Cortisol|cortisol|hormones|blood|timed|1-2 days
insulin|Insulin|Insuline|insulin,insuline|hormones|blood|fast8|1-2 days
pth|Parathyroid hormone (PTH)|Parathormone (PTH)|pth,parathyroid,parathormone|hormones|blood|nofast|1-3 days
bhcg_blood|Beta hCG (blood pregnancy test)|Bêta-hCG sanguin|beta hcg,bhcg,pregnancy blood,hcg|hormones|blood|nofast|same day
bhcg_urine|Urine pregnancy test|Test de grossesse urinaire|pregnancy test,urine pregnancy,test de grossesse|hormones|urine|urine|same day
vitd|Vitamin D|Vitamine D|vitamin d,vitamine d,25 oh|vitamins|blood|nofast|1-3 days
b12|Vitamin B12|Vitamine B12|b12,vitamin b12,vitamine b12|vitamins|blood|nofast|1-3 days
folate|Folate|Folates|folate,folic acid|vitamins|blood|nofast|1-3 days
ferritin|Ferritin|Ferritine|ferritin,ferritine|vitamins|blood|nofast|same day to 1 day
iron|Iron studies|Bilan martial (fer)|iron,serum iron,bilan martial,transferrin|vitamins|blood|fast8|same day to 1 day
troponin|Troponin|Troponine|troponin,troponine|cardiac|blood|nofast|same day (urgent)
bnp|BNP / NT-proBNP|BNP / NT-proBNP|bnp,nt probnp|cardiac|blood|nofast|same day
ck|Creatine kinase (CK)|Créatine kinase (CK)|ck,creatine kinase,cpk|cardiac|blood|nofast|same day
ckmb|CK-MB|CK-MB|ck mb,ckmb|cardiac|blood|nofast|same day
psa|PSA (prostate)|PSA (prostate)|psa,prostate|cancer|blood|psa|1-2 days
cea|CEA|ACE (antigène carcino-embryonnaire)|cea,ace marker|cancer|blood|nofast|1-3 days
ca125|CA 125|CA 125|ca125,ca 125|cancer|blood|nofast|1-3 days
ca199|CA 19-9|CA 19-9|ca19,ca 19 9|cancer|blood|nofast|1-3 days
afp|AFP (alpha-fetoprotein)|AFP (alpha-fœtoprotéine)|afp,alpha fetoprotein|cancer|blood|nofast|1-3 days
ca153|CA 15-3|CA 15-3|ca15,ca 15 3|cancer|blood|nofast|1-3 days
urinalysis|Urinalysis (dipstick)|Analyse d'urine (bandelette)|urinalysis,urine dipstick,analyse urine,bandelette|urine_stool|urine|urine|same day
urine_micro|Urine microscopy|Examen microscopique des urines|urine microscopy,ecbu microscopy|urine_stool|urine|urine|same day
urine_culture|Urine culture (ECBU)|ECBU (culture d'urine)|urine culture,ecbu|urine_stool|urine|urine|2-3 days
urine_protein|Urine protein/creatinine ratio|Protéinurie/créatininurie|protein creatinine,proteinuria,proteinurie|urine_stool|urine|urine|same day to 1 day
microalbumin|Urine microalbumin|Microalbuminurie|microalbumin,microalbuminurie|urine_stool|urine|urine|same day to 1 day
stool_micro|Stool microscopy (parasites)|Examen parasitologique des selles|stool microscopy,stool parasites,coprologie,parasites selles|urine_stool|stool|stool|same day to 1 day
stool_occult|Stool occult blood (FIT)|Sang occulte dans les selles|occult blood,fit test,sang occulte|urine_stool|stool|stool|1-2 days
stool_culture|Stool culture|Coproculture|stool culture,coproculture|urine_stool|stool|stool|2-4 days
pt_inr|PT / INR|TP / INR|pt inr,inr,prothrombin,taux de prothrombine|coagulation|blood|nofast|same day
aptt|APTT|TCK / TCA|aptt,tca,tck|coagulation|blood|nofast|same day
fibrinogen|Fibrinogen|Fibrinogène|fibrinogen,fibrinogene|coagulation|blood|nofast|same day
ddimer|D-dimer|D-dimères|d dimer,ddimer,d dimeres|coagulation|blood|nofast|same day
blood_culture|Blood culture|Hémoculture|blood culture,hemoculture|microbiology|blood|culture|2-5 days
wound_swab|Wound swab culture|Culture de plaie|wound swab,wound culture,plaie|microbiology|swab|culture|2-4 days
throat_swab|Throat swab culture|Prélèvement de gorge|throat swab,gorge|microbiology|swab|culture|2-3 days
sputum_culture|Sputum culture|Culture d'expectoration|sputum culture,expectoration|microbiology|sputum|culture|2-4 days
hvs|High vaginal swab|Prélèvement vaginal|vaginal swab,hvs,prelevement vaginal|microbiology|swab|swab|2-3 days
semen|Semen analysis|Spermogramme|semen,sperm,spermogramme|screening|semen|semen|same day to 1 day
pap|Pap smear (cervical screening)|Frottis cervico-vaginal (Pap)|pap,pap smear,frottis,cervical screening,frottis cervico vaginal|screening|cervical sample|pap|1-3 weeks
allergy_ige|Total IgE (allergy)|IgE totales (allergie)|ige,allergy,allergie|screening|blood|nofast|1-3 days
ana|ANA (antinuclear antibodies)|Anticorps antinucléaires (ANA)|ana,antinuclear,anticorps antinucleaires|screening|blood|nofast|2-5 days
rf|Rheumatoid factor|Facteur rhumatoïde|rheumatoid factor,facteur rhumatoide|screening|blood|nofast|1-2 days
anticcp|Anti-CCP|Anti-CCP|anti ccp|screening|blood|nofast|2-5 days
crp|CRP (C-reactive protein)|CRP (protéine C réactive)|crp,c reactive|screening|blood|nofast|same day
procalcitonin|Procalcitonin|Procalcitonine|procalcitonin,procalcitonine|screening|blood|nofast|same day
carrier|Genetic carrier screening|Dépistage génétique de porteur|carrier screening,genetic screening,depistage genetique|screening|blood or saliva|nofast|1-3 weeks
drug_screen|Urine drug screen|Dépistage toxicologique urinaire|drug screen,toxicology,toxicologique|screening|urine|urine|same day
ovulation|Ovulation (LH) urine test|Test d'ovulation urinaire|ovulation test,test ovulation|screening|urine|urine|same day"""

def _tests():
    out = []
    for line in _TESTS.strip().splitlines():
        tid, en, fr, aliases, cat, sample, prep, tat = line.split("|")
        out.append({"id": tid, "name_en": en, "name_fr": fr,
                    "aliases": [a.strip() for a in aliases.split(",") if a.strip()],
                    "category": cat, "sample": sample, "prep": prep, "turnaround": tat})
    return out

TESTS = _tests()
TEST_BY_ID = {t["id"]: t for t in TESTS}

CONDITIONS = {
 "malaria": (["malaria_rdt","malaria_micro","cbc"],
   "For suspected malaria, laboratories commonly use a rapid test and/or microscopy, sometimes with a full blood count. Come promptly, especially with fever; preparation is usually none.",
   "Pour un paludisme suspecté, on utilise souvent un test rapide et/ou une goutte épaisse, parfois avec une NFS. Venez rapidement, surtout avec fièvre ; généralement aucune préparation."),
 "diabetes": (["hba1c","glucose_fast","ogtt","kidney","microalbumin"],
   "Diabetes monitoring commonly involves HbA1c and glucose tests, plus kidney checks. HbA1c needs no fasting; fasting glucose needs 8 to 12 hours fasting.",
   "Le suivi du diabète comprend souvent HbA1c et glycémie, plus le bilan rénal. HbA1c sans jeûne ; glycémie à jeun après 8 à 12 heures de jeûne."),
 "anemia": (["cbc","ferritin","iron","b12","folate","sickle"],
   "Anemia work-up commonly starts with a full blood count, then iron, ferritin, B12 or folate as the doctor decides. Usually no fasting for the blood count.",
   "Le bilan d'anémie commence souvent par une NFS, puis fer, ferritine, B12 ou folates selon le médecin. Généralement sans jeûne pour la NFS."),
 "kidney": (["kidney","electrolytes","urine_protein","microalbumin"],
   "Kidney checks commonly include creatinine/urea in blood and protein in urine. Bring your medicine list; drink water normally unless told otherwise.",
   "Le bilan rénal comprend souvent créatinine/urée sanguines et protéinurie. Apportez vos médicaments ; buvez normalement sauf avis contraire."),
 "liver": (["lft","bilirubin","hepb","hepc"],
   "Liver checks commonly include liver enzymes and bilirubin, sometimes hepatitis tests. Tell the laboratory about alcohol and medicines; fasting is usually not required.",
   "Le bilan hépatique comprend enzymes et bilirubine, parfois les hépatites. Signalez alcool et médicaments ; jeûne généralement non requis."),
 "thyroid": (["tsh","ft4","ft3"],
   "Thyroid checks commonly start with TSH, sometimes free T4. Take thyroid medicine as your doctor advised and tell the laboratory the timing.",
   "Le bilan thyroïdien commence souvent par la TSH, parfois T4 libre. Prenez votre traitement selon le médecin et signalez l'heure de prise."),
 "hiv": (["hiv","cbc","kidney","lft"],
   "HIV testing is a blood test with confidential counselling pathways. No fasting is needed. A reactive screening result always needs confirmatory testing by the care team.",
   "Le test VIH est une prise de sang avec accompagnement confidentiel. Aucun jeûne. Un dépistage réactif nécessite toujours une confirmation par l'équipe soignante."),
 "hepatitis": (["hepb","hepc","lft"],
   "Hepatitis B and C screening are blood tests, often with liver tests. No fasting is usually needed.",
   "Le dépistage des hépatites B et C se fait par prise de sang, souvent avec bilan hépatique. Généralement sans jeûne."),
 "tb": (["tb_genexpert","tb_afb","hiv"],
   "TB testing commonly uses a sputum GeneXpert test. The laboratory will explain how to cough up a deep sputum sample safely; wear a mask if you are coughing.",
   "Le diagnostic de tuberculose utilise souvent le GeneXpert sur crachat. Le laboratoire expliquera comment expectorer en sécurité ; portez un masque si vous toussez."),
 "pregnancy": (["bhcg_urine","bhcg_blood","cbc","blood_group","hiv","syphilis","hepb"],
   "Pregnancy testing can be urine or blood beta hCG. Antenatal panels often add blood count, blood group, HIV, syphilis and hepatitis B. First-morning urine is best for early urine tests.",
   "Le test de grossesse peut être urinaire ou bêta-hCG sanguin. Le bilan prénatal ajoute souvent NFS, groupe sanguin, VIH, syphilis et hépatite B. Urine du matin préférable au début."),
 "hypertension": (["kidney","electrolytes","lipids","glucose_fast","urinalysis"],
   "Hypertension work-up commonly includes kidney function, electrolytes, lipids, glucose and urine tests. Fasting may be needed for lipids/glucose.",
   "Le bilan d'hypertension comprend souvent fonction rénale, ionogramme, lipides, glycémie et urine. Jeûne possible pour lipides/glycémie."),
 "asthma": (["cbc","allergy_ige","crp"],
   "Asthma assessment is mainly clinical and lung-function based; laboratory tests such as blood count or allergy IgE are only sometimes added by the doctor. Breathing difficulty is urgent: seek care immediately.",
   "L'asthme s'évalue surtout cliniquement et par exploration respiratoire ; NFS ou IgE parfois ajoutés par le médecin. Difficulté à respirer = urgence immédiate."),
 "sickle_cell": (["sickle","cbc","retic"],
   "Sickle cell assessment commonly uses hemoglobin electrophoresis with a blood count. No fasting is usually needed; bring previous results if you have them.",
   "L'évaluation de la drépanocytose utilise l'électrophorèse de l'hémoglobine avec NFS. Généralement sans jeûne ; apportez vos anciens résultats."),
 "prostate": (["psa","urinalysis","kidney"],
   "Prostate assessment may include PSA blood test and urine tests as the doctor decides. PSA preparation: avoid ejaculation and vigorous cycling for 48 hours before if your doctor agrees.",
   "L'évaluation prostatique peut inclure PSA et urine selon le médecin. Préparation PSA : éviter éjaculation et vélo intense 48 heures avant si le médecin est d'accord."),
 "cervical": (["pap","hvs"],
   "Cervical screening uses a Pap smear sample taken at the clinic. Avoid intercourse, vaginal creams and douching for 48 hours before.",
   "Le dépistage du col utilise un frottis prélevé à la clinique. Évitez rapports, crèmes vaginales et douches 48 heures avant."),
}
CONDITION_ALIASES = {
 "malaria": ("malaria","paludisme"), "diabetes": ("diabetes","diabete","diabetic"),
 "anemia": ("anemia","anaemia","anemie"), "kidney": ("kidney disease","renal disease","maladie renale"),
 "liver": ("liver disease","maladie du foie"), "thyroid": ("thyroid","thyroide"),
 "hiv": ("hiv","vih"), "hepatitis": ("hepatitis","hepatite"), "tb": ("tuberculosis","tuberculose","tb test"),
 "pregnancy": ("pregnancy","pregnant","grossesse","enceinte"),
 "hypertension": ("hypertension","high blood pressure","tension arterielle"),
 "asthma": ("asthma","asthme"), "sickle_cell": ("sickle","drepanocytose"),
 "prostate": ("prostate",), "cervical": ("cervical","col de l uterus","cervix"),
}

def find_test(text: str):
    t = " " + _norm(text) + " "
    best, best_len = None, 0
    for test in TESTS:
        for alias in [test["name_en"], test["name_fr"]] + test["aliases"]:
            a = _norm(alias)
            if (len(a) >= 2 and f" {a} " in t) or (len(a) >= 4 and a in t):
                if len(a) > best_len:
                    best, best_len = test, len(a)
    if best:
        return best
    # fuzzy: compare words against alias tokens
    words = [w for w in t.split() if len(w) >= 4]
    best, best_score = None, 0.88
    for test in TESTS:
        for alias in test["aliases"]:
            for w in words:
                score = difflib.SequenceMatcher(None, w, _norm(alias)).ratio()
                if score > best_score:
                    best, best_score = test, score
    return best

def find_condition(text: str):
    t = _norm(text)
    for key, aliases in CONDITION_ALIASES.items():
        if any(_norm(a) in t for a in aliases):
            return key
    return None

def prep_reply(test: dict, lang: str) -> str:
    lang = lang if lang in TEMPLATE else "en"
    name = test["name_fr"] if lang == "fr" else test["name_en"]
    prep = PREP[test["prep"]].get(lang, PREP[test["prep"]]["en"])
    return TEMPLATE[lang].format(name=name, sample=test["sample"], prep=prep, tat=test["turnaround"])

def category_list(lang: str) -> str:
    lang = lang if lang in TEMPLATE else "en"
    lines = []
    for cat, names in CATEGORIES.items():
        examples = ", ".join(t["name_en"] for t in TESTS if t["category"] == cat)[:110]
        lines.append(f"{names.get(lang, names['en'])}: {examples}")
    return " | ".join(lines)
