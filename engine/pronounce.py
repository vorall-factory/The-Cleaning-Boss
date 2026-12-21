"""OWNER RULE: countries, cities, towns and peoples are pronounced properly.

Kokoro guesses foreign names from their English spelling ("Medellin" -> "MED-uh-lin"). Kokoro lets us give the
exact sounds instead: in the text the voice reads, a name is written as [Medellin](/mˌɛdəjˈin/) - the captions
never see this, only the voice.

1. LEXICON below: hand-checked sounds for places and peoples the channel covers often.
2. Every new script: Gemini lists any other place / people names in it with their sounds (in Kokoro's sound
   alphabet); each answer is checked (only real sound symbols, stress marks in the right place) before use.
   A name that fails the check is read the normal way - it never breaks the voice.

Sound alphabet (Kokoro / misaki, American): vowels æ ɑ ə ɛ ɪ i u ʊ ʌ ɔ ɜ, A = "ay", I = "eye", O = "oh",
W = "ow", Y = "oy"; consonants b d f ɡ h j(y) k l m n ŋ p ɹ(r) s ʃ t θ ð v w z ʒ ʤ(j) ʧ(ch);
stress: ˈ (main) and ˌ (second) go right BEFORE the stressed vowel.
"""
from __future__ import annotations

import re
import unicodedata

LEXICON = {
    # Colombia
    "Medellin": "mˌɛdəjˈin", "Bogota": "bˌOɡətˈɑ", "Cartagena": "kˌɑɹtəhˈAnə", "Cali": "kˈɑli",
    "Barranquilla": "bˌɑɹənkˈijə", "Antioquia": "ˌæntiˈOkiə", "Pereira": "pəɹˈAɹə", "Bucaramanga": "bˌukəɹəmˈɑŋɡə",
    "El Poblado": "ˌɛl pəblˈɑdO", "Envigado": "ˌɛnvɪɡˈɑdO", "Guatape": "ɡwˌɑtəpˈA",
    # Mexico & Central America
    "Guadalajara": "ɡwˌɑdəlɑhˈɑɹə", "Oaxaca": "wəhˈɑkə", "Puerto Vallarta": "pwˌɛɹtO vəjˈɑɹtə",
    "Merida": "mˈɛɹɪdə", "Queretaro": "kəɹˈɛtəɹO", "San Miguel de Allende": "sˌɑn miɡˈɛl dA ɑjˈɛndA",
    "Guanajuato": "ɡwˌɑnəhwˈɑtO", "Tulum": "tulˈum", "Cancun": "kænkˈun", "Playa del Carmen": "plˌIə dɛl kˈɑɹmən",
    "Mazatlan": "mˌɑzətlˈɑn", "Ensenada": "ˌɛnsənˈɑdə", "Chiapas": "ʧiˈɑpəs", "Lake Chapala": "lˌAk ʧəpˈɑlə",
    "Chapala": "ʧəpˈɑlə", "Ajijic": "ˌɑhihˈik", "Antigua": "æntˈiɡwə", "Atitlan": "ˌɑtitlˈɑn",
    "Boquete": "bOkˈɛtA", "Coronado": "kˌɔɹənˈɑdO", "Granada": "ɡɹənˈɑdə", "Roatan": "ɹˌOətˈɑn",
    # South America
    "Cuenca": "kwˈɛŋkə", "Quito": "kˈitO", "Cusco": "kˈuskO", "Puno": "pˈunO", "Titicaca": "tˌitikˈɑkə",
    "Lima": "lˈimə", "Arequipa": "ˌɑɹəkˈipə", "Montevideo": "mˌɑntəvɪdˈAO", "Asuncion": "əsˌunsiˈOn",
    "Valparaiso": "vˌælpəɹəˈizO", "Florianopolis": "flˌɔɹiənˈɑpəlɪs", "Salvador da Bahia": "sˈælvədɔɹ də bəˈiə",
    "Uros": "ˈuɹOs",
    # Africa
    "Accra": "əkɹˈɑ", "Kumasi": "kumˈɑsi", "Cape Coast": "kˌAp kˈOst", "Lagos": "lˈAɡOs", "Dakar": "dəkˈɑɹ",
    "Kigali": "kɪɡˈɑli", "Addis Ababa": "ˌædɪs ˈæbəbə", "Zanzibar": "zˈænzɪbɑɹ", "Marrakech": "mˌæɹəkˈɛʃ",
    "Mursi": "mˈʊɹsi", "Maasai": "mɑsˈI", "Himba": "hˈɪmbə", "Hadza": "hˈædzə", "Omo Valley": "ˈOmO vˈæli",
    # Asia & Pacific
    "Chiang Mai": "ʧˌiɑŋ mˈI", "Chiang Rai": "ʧˌiɑŋ ɹˈI", "Hua Hin": "hwˌɑ hˈɪn", "Phuket": "pˌukˈɛt",
    "Da Nang": "dˌɑ nˈɑŋ", "Hoi An": "hˌYɪ ˈɑn", "Penang": "pənˈæŋ", "Kuala Lumpur": "kwˌɑlə lˈʊmpʊɹ",
    "Ubud": "ˈubʊd", "Cebu": "sAbˈu", "Dumaguete": "dˌuməɡˈɛtA", "Tbilisi": "təbɪlˈisi", "Mosuo": "mˈOswO",
    "Sentinelese": "sˌɛntɪnəlˈiz", "North Sentinel": "nˈɔɹθ sˈɛntɪnəl",
    # Europe
    "Algarve": "ælɡˈɑɹv", "Ljubljana": "ljˌublijˈɑnə", "Krakow": "kɹˈɑkʊf",
}

VOWELS = set("æɑəɛɪiuʊʌɔɜAIOWYᵊ")
ALLOWED = VOWELS | set("bdfɡhjklmnŋpɹstʃθðvwzʒʤʧɾʔ ˈˌː")


def _plain(s: str) -> str:
    return unicodedata.normalize("NFKD", str(s or "")).encode("ascii", "ignore").decode()


_IPA = [("eɪ", "A"), ("aɪ", "I"), ("oʊ", "O"), ("əʊ", "O"), ("aʊ", "W"), ("ɔɪ", "Y"), ("ɝ", "ɜɹ"), ("ɚ", "əɹ"),
        ("r", "ɹ"), ("g", "ɡ"), ("ɫ", "l"), ("tʃ", "ʧ"), ("dʒ", "ʤ"), ("e", "A"), ("o", "O"), ("a", "ɑ")]


def normalise(phon: str) -> str:
    """Plain IPA (what Gemini often writes) -> Kokoro's American sound symbols: eɪ->A, aɪ->I, oʊ->O, aʊ->W..."""
    p = str(phon or "").strip().strip("/").replace("'", "ˈ").replace(".", "")
    for a, b in _IPA:
        p = p.replace(a, b)
    return p


def valid(phon: str) -> bool:
    """Only real sound symbols, at least one vowel, and every stress mark right before a vowel."""
    p = str(phon or "").strip().strip("/")
    if not p or len(p) > 80 or any(c not in ALLOWED for c in p) or not any(c in VOWELS for c in p):
        return False
    for i, c in enumerate(p):
        if c in "ˈˌ" and (i + 1 >= len(p) or p[i + 1] not in VOWELS):
            return False
    return True


def _pattern(names):
    keys = sorted(names, key=len, reverse=True)           # "Chiang Mai" before "Mai", "Lake Chapala" before "Chapala"
    return re.compile(r"(?<![\w\[])(" + "|".join(re.escape(k) for k in keys) + r")(?![\w\]])", re.I) if keys else None


def apply(text: str, extra: dict | None = None) -> str:
    """Text for the VOICE only: names written with their exact sounds. Accents in the text don't matter."""
    if not text:
        return text
    lex = dict(LEXICON)
    for k, v in (extra or {}).items():
        v = normalise(v)
        if valid(v):
            lex.setdefault(_plain(k).strip(), v)
    by_plain = {k.lower(): v for k, v in lex.items()}
    plain = _plain(text)
    if len(plain) != len(text):                           # rare symbols dropped: fall back to matching the text as is
        plain = text
    pat = _pattern(lex.keys())
    if not pat:
        return text
    out, last = [], 0
    for m in pat.finditer(plain):
        out.append(text[last:m.start()])
        shown = text[m.start():m.end()]
        out.append(f"[{shown}](/{by_plain[m.group(1).lower()]}/)")
        last = m.end()
    out.append(text[last:])
    return "".join(out)


ASK = """List every place name, people name or other non-English word in this travel video script that an American
text-to-speech voice might say wrong (cities, towns, regions, countries with unusual names, tribes, foods...).
For each, give how a well-informed American documentary narrator says it, in this exact sound alphabet:
vowels: æ (cat) ɑ (father) ə (about) ɛ (bed) ɪ (sit) i (see) u (blue) ʊ (book) ʌ (cup) ɔ (law) A (say) I (eye)
O (go) W (now) Y (boy); consonants: b d f ɡ h j (yes) k l m n ŋ (sing) p ɹ (red) s ʃ (she) t θ (thin) ð (this)
v w z ʒ (vision) ʤ (jam) ʧ (church); stress: put ˈ right BEFORE the vowel of the strongest syllable, ˌ before a
weaker stressed vowel. Examples: Medellin = mˌɛdəjˈin, Oaxaca = wəhˈɑkə, Accra = əkɹˈɑ, Chiang Mai = ʧˌiɑŋ mˈI.
Skip ordinary English words and names any American says right (Mexico, Ghana, Paris, Thailand).
Write the name exactly as it appears in the script (with its accents).
SCRIPT:
{text}
Return JSON: {{"names": [{{"name": "...", "sounds": "..."}}]}}"""


def from_script(script: dict, ask, model: str) -> dict:
    """{name: sounds} for names in this script that the built-in list does not cover. Never raises."""
    try:
        parts = [s["narration"] for sec in script.get("sections", []) for s in sec.get("scenes", [])]
        parts += [s["narration"] for s in (script.get("short") or {}).get("scenes", [])]
        text = " ".join(parts)[:30000]
        out = ask(ASK.format(text=text), model, temperature=0.1)
        if isinstance(out, list):
            out = {"names": out}
        found = {}
        known = {k.lower() for k in LEXICON}
        for item in (out or {}).get("names") or []:
            if not isinstance(item, dict):
                continue
            name, snd = str(item.get("name") or "").strip(), normalise(item.get("sounds"))
            if any(ch.isdigit() for ch in name):          # codes like "PDE10A": read them normally
                continue
            if name and _plain(name).lower() not in known and valid(snd) and name.lower() in text.lower():
                found[name] = snd
        print(f"[pronounce] {len(found)} extra names checked: " + ", ".join(f"{k}={v}" for k, v in list(found.items())[:12]))
        return found
    except Exception as e:
        print(f"[pronounce] skipped ({str(e)[:100]})")
        return {}
