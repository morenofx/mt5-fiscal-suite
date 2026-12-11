#!/usr/bin/env python3
"""
Controllo leggi per la Partita IVA forfettaria (gira sul Mac Mini).

- Scarica regole.js da GitHub Pages (i valori che usa piva.html).
- Chiede a Claude (CLI sul Mini, solo WebSearch/WebFetch) se sul web ufficiale
  c'e' qualcosa di cambiato o in arrivo rispetto a quei valori.
- Se trova novita' nuove (non gia' segnalate) manda UN messaggio Telegram
  col webhook n8n sdx-avviso, con il link alla fonte. Se non trova niente, tace.
- Se qualcosa si rompe (Claude non loggato, rete) avvisa una volta sola.

Non cambia niente da solo: le regole si aggiornano a mano dopo la verifica.

Uso:  python3 leggi.py          giro normale
      python3 leggi.py --prova  stampa invece di mandare su Telegram
"""
import hashlib, json, os, re, subprocess, sys, urllib.request
from datetime import date, datetime

DIR = os.path.dirname(os.path.abspath(__file__))
STATO = os.path.join(DIR, 'stato.json')
CACHE = os.path.join(DIR, 'regole_ultime.json')
REGOLE_URL = 'https://morenofx.github.io/mt5-fiscal-suite/regole.js'
APP_URL = 'https://morenofx.github.io/mt5-fiscal-suite/piva.html'
AVVISO_URL = os.environ.get('SDX_AVVISO_URL', 'http://localhost:5678/webhook/sdx-avviso')
PROVA = '--prova' in sys.argv
CLAUDE = next((p for p in [os.path.expanduser('~/.local/bin/claude'), '/opt/homebrew/bin/claude'] if os.path.exists(p)), 'claude')

TEMI = """
1. Regime forfettario: limite ricavi (85.000 €), coefficienti di redditivita' (58.29.00 = 67%, 47.71.10 = 40%),
   imposta sostitutiva 5% start-up / 15%, cause ostative, soglia di reddito da lavoro dipendente dell'anno prima.
2. INPS gestione artigiani e commercianti: minimale, contributo fisso, aliquote (circolare annuale INPS),
   riduzione 35% per forfettari, esonero/prevalenza per chi e' lavoratore dipendente a tempo pieno.
3. IVA reverse charge per forfettari su acquisti UE (autofatture TD17/TD18/TD19, integrazione, versamento
   trimestrale col 16 del secondo mese), e-commerce/OSS, Etsy e marketplace.
4. Scadenze e proroghe F24: saldo e acconti imposta sostitutiva (30 giugno / 30 novembre), proroghe estive,
   diritto camerale, dichiarazione Redditi PF (31 ottobre), proroga 1-20 agosto.
5. Tassazione crypto (quadro RT, aliquota, franchigia, quadro RW, IVCA) e forex/CFD (quadro RT, IVAFE).
"""


def telegram(testo):
    if PROVA:
        print('[TELEGRAM prova]\n' + testo)
        return True
    corpo = json.dumps({'testo': testo[:3800], 'bottoni': []}).encode()
    req = urllib.request.Request(AVVISO_URL, data=corpo, headers={'content-type': 'application/json'})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return 200 <= r.status < 300
    except Exception as e:
        print('Telegram non mandato:', e)
        return False


def carica_stato():
    try:
        return json.load(open(STATO, encoding='utf-8'))
    except Exception:
        return {'segnalate': {}, 'guasto': '', 'ultimo': ''}


def salva_stato(st):
    json.dump(st, open(STATO, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)


def regole():
    try:
        with urllib.request.urlopen(REGOLE_URL + '?t=' + datetime.now().strftime('%Y%m%d%H%M'), timeout=30) as r:
            js = r.read().decode('utf-8')
        m = re.search(r'/\*REGOLE\*/(.*)/\*FINE\*/', js, re.S)
        dati = json.loads(m.group(1))
        json.dump(dati, open(CACHE, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        return dati
    except Exception as e:
        print('regole.js non scaricato, uso la copia locale:', e)
        return json.load(open(CACHE, encoding='utf-8'))


def chiedi_a_claude(reg):
    oggi = date.today().isoformat()
    prompt = f"""Oggi e' il {oggi}. Sei il controllore fiscale di un lavoratore dipendente italiano a tempo pieno
che ha anche una partita IVA forfettaria (vendite software MQL5 e magliette Etsy, acquisti da fornitori UE)
e fa trading crypto e forex come privato.

Questi sono i valori di legge che la sua app usa adesso (JSON):
{json.dumps(reg, ensure_ascii=False)}

Cerca sul web (prima le fonti ufficiali: agenziaentrate.gov.it, inps.it, gazzettaufficiale.it, mef.gov.it,
poi FiscoOggi, Il Sole 24 Ore, IPSOA) se negli ultimi 60 giorni e' uscito o e' stato approvato qualcosa che
CAMBIA uno di questi valori o una regola su questi temi, oppure se e' uscito il valore che l'app segna come
"da confermare":
{TEMI}
Riporta SOLO novita' vere e verificate che lo riguardano: niente proposte non approvate, niente cose gia'
uguali ai valori sopra, niente consigli generici. Se non c'e' niente, la lista e' vuota.

Prima di rispondere fai DAVVERO almeno 5 ricerche web (una per tema) e apri le pagine ufficiali che trovi.
Alla fine elenca anche in "controllato" cosa hai verificato (tema -> fonte), cosi' si vede che hai cercato.

Rispondi SOLO con questo JSON, senza altro testo:
{{"novita": [{{"titolo": "...", "cosa_cambia": "in parole semplici, 1-2 frasi", "da_quando": "AAAA-MM-GG o anno",
"valore_vecchio": "...", "valore_nuovo": "...", "chiave_regole": "es. anni.2027.inps.minimale oppure informazione",
"fonte": "URL", "ufficiale": true}}], "controllato": [{{"tema": "...", "fonte": "URL", "esito": "invariato / nuovo valore"}}]}}"""
    permessi = ['WebSearch', 'WebFetch']
    vietati = ['Bash', 'Write', 'Edit', 'NotebookEdit', 'Read', 'Glob', 'Grep', 'Skill', 'Task']
    env = dict(os.environ, PATH=os.path.expanduser('~/.local/bin') + ':/opt/homebrew/bin:/usr/bin:/bin')
    p = subprocess.run([CLAUDE, '-p', '--output-format', 'text', '--model', 'sonnet',
                        '--allowedTools', *permessi, '--disallowedTools', *vietati],
                       input=prompt, capture_output=True, text=True, timeout=1500, cwd=DIR, env=env)
    out = (p.stdout or '').strip()
    open(os.path.join(DIR, 'ultima_risposta.txt'), 'w', encoding='utf-8').write(oggi + '\n' + out + '\n---\n' + (p.stderr or ''))
    if p.returncode != 0 or not out:
        raise RuntimeError('Claude non ha risposto (' + ((p.stderr or out)[-300:]).strip() + ')')
    m = re.search(r'\{.*\}', out, re.S)
    if not m:
        raise RuntimeError('risposta senza JSON: ' + out[:200])
    dati = json.loads(m.group(0))
    if not dati.get('controllato'):
        raise RuntimeError('Claude non ha fatto le ricerche (nessuna fonte controllata)')
    return dati.get('novita', [])


def main():
    st = carica_stato()
    st['ultimo'] = datetime.now().isoformat(timespec='minutes')
    try:
        reg = regole()
        nov = chiedi_a_claude(reg)
    except Exception as e:
        msg = str(e)
        print('GUASTO:', msg)
        login = 'login' in msg.lower() or 'auth' in msg.lower()
        if st.get('guasto') != msg[:80]:
            telegram('⚠️ Controllo leggi P.IVA non riuscito: ' + msg[:300] +
                     ('\nSul Mini: Terminale, ~/.local/bin/claude, poi /login.' if login else ''))
            st['guasto'] = msg[:80]
        salva_stato(st)
        return
    st['guasto'] = ''
    nuove = []
    for n in nov:
        if not n.get('fonte'):
            continue
        k = hashlib.sha1((n.get('titolo', '') + '|' + n.get('valore_nuovo', '')).lower().encode()).hexdigest()[:12]
        if k in st['segnalate']:
            continue
        st['segnalate'][k] = {'il': date.today().isoformat(), 'titolo': n.get('titolo', '')}
        nuove.append(n)
    print(datetime.now().isoformat(timespec='minutes'), 'novita trovate:', len(nov), 'nuove:', len(nuove))
    if nuove:
        righe = ['📜 Novità fiscali per la tua P.IVA (' + str(len(nuove)) + ')']
        for n in nuove:
            righe.append('')
            righe.append('• ' + n.get('titolo', ''))
            if n.get('cosa_cambia'):
                righe.append(n['cosa_cambia'])
            if n.get('valore_nuovo'):
                righe.append('Prima: ' + str(n.get('valore_vecchio', '?')) + ' → ora: ' + str(n['valore_nuovo']) +
                             (' (dal ' + str(n['da_quando']) + ')' if n.get('da_quando') else ''))
            righe.append(('Fonte ufficiale: ' if n.get('ufficiale') else 'Fonte (da verificare): ') + n['fonte'])
        righe.append('')
        righe.append('Dillo a Claude: verifica e aggiorna regole.js. App: ' + APP_URL)
        telegram('\n'.join(righe))
    salva_stato(st)


if __name__ == '__main__':
    main()
