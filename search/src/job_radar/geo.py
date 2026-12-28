"""Decides from a location string whether someone living in the country of Georgia can apply.

yes     - worldwide, EMEA, a European time zone, CIS/Caucasus, or Georgia itself
europe  - only the EU or named European countries (kept, but low priority)
outside - only places outside Europe and Georgia (the one result that removes a job)
unclear - anything else, including shortened lists ("+ 7 more") and plain "Europe", which may or may not include Georgia
"""
from __future__ import annotations

import re

GEORGIA = r"\bgeorgia\b|грузи[яиюе]|🇬🇪|\bt['’]?bilisi\b|тбилиси|\bbatumi\b|батуми|საქართველო|თბილის|ბათუმ"
US = r"\bu\.?s\.?a?\b|united states|\bamerica\b(?! latina)|сша|🇺🇸|\bnew york\b|\bnyc\b|san francisco|\bsf\b|california|texas|boston|chicago|seattle|atlanta|houston"
WORLD = (r"world ?wide|\bworld\b|anywhere(?! in (?:the )?(?:u\.?s|united|pt|et|canada|north|latin|india|eu\b))|\bglobal(?:ly)?\b|any country|any location"
         r"|любо[йм] (?:точк|стран|мест|локац)|по всему миру|отовсюду|весь мир|\bemea\b|caucas|кавказ|\bcis\b|\bснг\b")
EUROPE_WIDE = r"\beurope\b(?!an union)|европ[аеыу]\b"
EUROPE_TIME = r"europe(?:an)? time ?zone|\bcet\b|\beet\b"
EU = r"\beu\b|\beea\b|european union|\bес\b|евросоюз|eu countries"

EUROPEAN = r"""albania|andorra|austria|belarus|belgium|bosnia|bulgaria|croatia|cyprus|czech|denmark|estonia|finland|france
germany|gibraltar|greece|hungary|iceland|ireland|italy|kosovo|latvia|liechtenstein|lithuania|luxembourg|malta|moldova|monaco
montenegro|netherlands|macedonia|norway|poland|portugal|romania|san marino|serbia|slovakia|slovenia|spain|sweden|switzerland
ukraine|united kingdom|\buk\b|england|scotland|wales\b|isle of man|jersey\b|guernsey
kyiv|porto\b(?! alegre)|aveiro|braga\b
london|berlin|munich|paris|madrid|barcelona|lisbon|warsaw|krak[oó]w|prague|vienna|amsterdam|dublin|limassol|larnaca|belgrade|sofia|bucharest|tallinn|vilnius|riga
кипр|серби|польш|португал|испани|герман|франц|итал|румын|болгар|хорват|черногор|македон|босни|латви|литв|эстон|финлянд|швец|норвег|дани[яи]|нидерланд|бельги|австри|швейцар|чехи|чешск|словаки|словени|венгр|греци|мальт|ирланд|великобритан|англи|украин|україн|беларус|молдов|албани
лимассол|белград|варшав|берлин|лондон|париж|мадрид|барселон|лиссабон|прага|вена|амстердам|хельсинки|минск|киев|київ""".replace("\n", "|")

# Countries that are neither in Europe nor Georgia. Armenia, Turkey, Kazakhstan etc. are here too:
# a list naming only them does not include Georgia.
OUTSIDE = r"""canada|mexico|brazil|argentina|chile|colombia|peru|uruguay|paraguay|ecuador|bolivia|venezuela|costa rica|panama|guatemala|el salvador|honduras|nicaragua|dominican|puerto rico|suriname|jamaica|trinidad
latam|latin america|south america|north america|central america|americas|caribbean|\bapac\b|asia[- ]pacific|southeast asia|south asia|east asia|\banz\b|oceania|\bafrica\b
india\b|pakistan|bangladesh|sri lanka|nepal|china|hong kong|taiwan|japan|korea|singapore|malaysia|indonesia|philippines|vietnam|thailand|cambodia|australia|new zealand
israel|united arab emirates|\buae\b|dubai|abu dhabi|saudi|qatar|kuwait|bahrain|oman|jordan|lebanon|egypt|morocco|tunisia|algeria|nigeria|kenya|ghana|south africa|ethiopia|uganda|tanzania
turkey|türkiye|armenia|azerbaijan|kazakhstan|uzbekistan|kyrgyzstan|tajikistan|russia
toronto|vancouver|bangalore|bengaluru|istanbul|tel aviv|yerevan|tashkent|almaty
канад|мексик|бразил|аргентин|инди[яию]\b|кита[йяе]|япони|сингапур|израил|оаэ|дуба[йе]|турци|армени|азербайджан|казахстан|узбекистан|киргиз|росси|\bрф\b|москв|санкт-петербург|ташкент|алматы|ереван|австрали|латинск|африк""".replace("\n", "|")

# Two-letter country codes, as job pages write them. GS is really "South Georgia and the South Sandwich Islands", but that isn't Georgia.
COUNTRY = dict(x.split(":") for x in (
    "AD:Andorra,AE:United Arab Emirates,AF:Afghanistan,AG:Antigua and Barbuda,AI:Anguilla,AL:Albania,AM:Armenia,AO:Angola,AQ:Antarctica,AR:Argentina,"
    "AS:American Samoa,AT:Austria,AU:Australia,AW:Aruba,AX:Åland Islands,AZ:Azerbaijan,BA:Bosnia and Herzegovina,BB:Barbados,BD:Bangladesh,BE:Belgium,"
    "BF:Burkina Faso,BG:Bulgaria,BH:Bahrain,BI:Burundi,BJ:Benin,BL:St. Barthélemy,BM:Bermuda,BN:Brunei,BO:Bolivia,BQ:Caribbean Netherlands,BR:Brazil,"
    "BS:Bahamas,BT:Bhutan,BV:Bouvet Island,BW:Botswana,BY:Belarus,BZ:Belize,CA:Canada,CC:Cocos (Keeling) Islands,CD:DR Congo,CF:Central African Republic,"
    "CG:Congo,CH:Switzerland,CI:Côte d'Ivoire,CK:Cook Islands,CL:Chile,CM:Cameroon,CN:China,CO:Colombia,CR:Costa Rica,CU:Cuba,CV:Cape Verde,CW:Curaçao,"
    "CX:Christmas Island,CY:Cyprus,CZ:Czechia,DE:Germany,DJ:Djibouti,DK:Denmark,DM:Dominica,DO:Dominican Republic,DZ:Algeria,EC:Ecuador,EE:Estonia,"
    "EG:Egypt,EH:Western Sahara,ER:Eritrea,ES:Spain,ET:Ethiopia,FI:Finland,FJ:Fiji,FK:Falkland Islands,FM:Micronesia,FO:Faroe Islands,FR:France,GA:Gabon,"
    "GB:United Kingdom,GD:Grenada,GE:Georgia,GF:French Guiana,GG:Guernsey,GH:Ghana,GI:Gibraltar,GL:Greenland,GM:Gambia,GN:Guinea,GP:Guadeloupe,"
    "GQ:Equatorial Guinea,GR:Greece,GS:South Sandwich Islands,GT:Guatemala,GU:Guam,GW:Guinea-Bissau,GY:Guyana,HK:Hong Kong,HM:Heard and McDonald Islands,"
    "HN:Honduras,HR:Croatia,HT:Haiti,HU:Hungary,ID:Indonesia,IE:Ireland,IL:Israel,IM:Isle of Man,IN:India,IO:British Indian Ocean Territory,IQ:Iraq,"
    "IR:Iran,IS:Iceland,IT:Italy,JE:Jersey,JM:Jamaica,JO:Jordan,JP:Japan,KE:Kenya,KG:Kyrgyzstan,KH:Cambodia,KI:Kiribati,KM:Comoros,KN:St. Kitts and Nevis,"
    "KP:North Korea,KR:South Korea,KW:Kuwait,KY:Cayman Islands,KZ:Kazakhstan,LA:Laos,LB:Lebanon,LC:St. Lucia,LI:Liechtenstein,LK:Sri Lanka,LR:Liberia,"
    "LS:Lesotho,LT:Lithuania,LU:Luxembourg,LV:Latvia,LY:Libya,MA:Morocco,MC:Monaco,MD:Moldova,ME:Montenegro,MF:St. Martin,MG:Madagascar,"
    "MH:Marshall Islands,MK:North Macedonia,ML:Mali,MM:Myanmar,MN:Mongolia,MO:Macao,MP:Northern Mariana Islands,MQ:Martinique,MR:Mauritania,MS:Montserrat,"
    "MT:Malta,MU:Mauritius,MV:Maldives,MW:Malawi,MX:Mexico,MY:Malaysia,MZ:Mozambique,NA:Namibia,NC:New Caledonia,NE:Niger,NF:Norfolk Island,NG:Nigeria,"
    "NI:Nicaragua,NL:Netherlands,NO:Norway,NP:Nepal,NR:Nauru,NU:Niue,NZ:New Zealand,OM:Oman,PA:Panama,PE:Peru,PF:French Polynesia,PG:Papua New Guinea,"
    "PH:Philippines,PK:Pakistan,PL:Poland,PM:St. Pierre and Miquelon,PN:Pitcairn Islands,PR:Puerto Rico,PS:Palestinian Territories,PT:Portugal,PW:Palau,"
    "PY:Paraguay,QA:Qatar,RE:Réunion,RO:Romania,RS:Serbia,RU:Russia,RW:Rwanda,SA:Saudi Arabia,SB:Solomon Islands,SC:Seychelles,SD:Sudan,SE:Sweden,"
    "SG:Singapore,SH:St. Helena,SI:Slovenia,SJ:Svalbard and Jan Mayen,SK:Slovakia,SL:Sierra Leone,SM:San Marino,SN:Senegal,SO:Somalia,SR:Suriname,"
    "SS:South Sudan,ST:São Tomé and Príncipe,SV:El Salvador,SX:Sint Maarten,SY:Syria,SZ:Eswatini,TC:Turks and Caicos Islands,TD:Chad,"
    "TF:French Southern Territories,TG:Togo,TH:Thailand,TJ:Tajikistan,TK:Tokelau,TL:Timor-Leste,TM:Turkmenistan,TN:Tunisia,TO:Tonga,TR:Turkey,"
    "TT:Trinidad and Tobago,TV:Tuvalu,TW:Taiwan,TZ:Tanzania,UA:Ukraine,UG:Uganda,UK:United Kingdom,UM:U.S. Outlying Islands,US:United States,UY:Uruguay,"
    "UZ:Uzbekistan,VA:Vatican City,VC:St. Vincent and Grenadines,VE:Venezuela,VG:British Virgin Islands,VI:U.S. Virgin Islands,VN:Vietnam,VU:Vanuatu,"
    "WF:Wallis and Futuna,WS:Samoa,XK:Kosovo,YE:Yemen,YT:Mayotte,ZA:South Africa,ZM:Zambia,ZW:Zimbabwe").split(","))
WIDE = 40      # a list this long wasn't typed by an employer
CODE = re.compile(r"[A-Z]{2,3}")

TRUNCATED = re.compile(r"\+ ?\d+ more|и ещ[её] \d+|и др\b|и других|и тд|и т\.? ?д|etc\b", re.I)
_BARE_REMOTE = re.compile(r"(?:^|[/|;•])\s*(?:fully |100% )?(?:remote|удал[её]нно|удал[её]нка)\s*(?:$|[/|;•])", re.I)


def _has(pattern: str, text: str) -> bool:
    return re.search(pattern, text, re.I) is not None


def classify(location: str) -> str:
    """See the module docstring. An empty or unrecognised location is always 'unclear'."""
    t = (location or "").strip()
    if not t:
        return "unclear"
    rest = re.sub(r"\batlanta\W{1,3}georgia\b", "", t, flags=re.I)
    if rest != t:       # The US state. Alone it stays "unclear"; in a list it must not count as the country.
        if _has(GEORGIA, rest):
            t = rest
        elif _has(EUROPEAN, rest) or _has(OUTSIDE, rest) or _has(WORLD, rest) or _has(EUROPE_WIDE, rest):
            t = "Atlanta " + rest
    us, europe, outside = _has(US, t), _has(EUROPEAN, t), _has(OUTSIDE, t)
    if _has(GEORGIA, t):
        # "Georgia, United States" is usually the US state.
        if (us or re.search(r"georgia\s*\(?(?:ga|us)", t, re.I)) and not (europe or outside or _has(WORLD, t)):
            return "unclear"
        return "yes"
    if _has(WORLD, t):
        return "yes"
    if _has(EUROPE_TIME, t):
        return "yes"
    if _has(EUROPE_WIDE, t):
        return "unclear"
    if TRUNCATED.search(t):
        return "unclear"
    if europe or _has(EU, t):
        return "europe"
    if us or outside:
        return "unclear" if _BARE_REMOTE.search(t) else "outside"
    return "unclear"


def usefulness(location: str, countries: list[str]) -> int:
    """Ranks versions of one job: open to Georgia first, then lists that might include it, and unknown last."""
    if not (location or "").strip() and not countries:
        return 0
    where = classify_job(location, countries)
    vague = where == "unclear" and not (countries or TRUNCATED.search(location) or _has(EUROPE_WIDE, location) or _has(GEORGIA, location))
    return {"yes": 5, "unclear": 2 if vague else 4, "europe": 3, "outside": 1}[where]


def names(countries: list[str]) -> list[str]:
    """Country codes as names: some pages list "US, PL, GE", others "Poland, Georgia"."""
    return [COUNTRY.get(c, c) for c in countries]


def classify_job(location: str, countries: list[str]) -> str:
    """Prefers a full structured country list; falls back to the free-text location."""
    if countries:
        countries = names(countries)
        exact = classify(", ".join(countries))
        if exact == "outside" and any(CODE.fullmatch(c) and classify(c) == "unclear" for c in countries):
            exact = "unclear"       # a code we can't read might be the country that matters
        if exact == "europe" and len(countries) >= WIDE and _has(EUROPE_WIDE, location):
            exact = "unclear"       # a site's own long list for the word "Europe" says no more than the word itself
        if exact != "unclear" or not location:
            # A list without Georgia next to "anywhere in the world" is contradictory: let a person look.
            told = classify(location)
            if (exact in ("outside", "europe") and told == "yes") or (exact == "yes" and told in ("outside", "europe")):
                return "unclear"
            return exact
    return classify(location)


# LinkedIn shows a job on the site of the country it is listed for: hr.linkedin.com is Croatia. "www" says nothing.
_LINKEDIN = re.compile(r"^https?://([a-z]{2})\.linkedin\.com/", re.I)


def listed_for(url: str) -> str:
    """The country a LinkedIn link is listed for, or ''."""
    m = _LINKEDIN.match(url)
    return COUNTRY.get(m.group(1).upper(), "") if m else ""
