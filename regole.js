/* =========================================================================
   Regole di legge usate da piva.html: e' l'UNICO posto dove stanno.
   Nessun dato personale qui (il file e' pubblico).

   Ogni mese ~/SDX/leggi/leggi.py sul Mac Mini legge questo file da
   GitHub Pages, cerca sul web se qualcosa e' cambiato e avvisa su Telegram.
   I valori si cambiano SOLO dopo aver verificato la fonte ufficiale.
   Il JSON sta tra i marcatori REGOLE / FINE: deve restare JSON valido.
   ========================================================================= */
window.REGOLE = /*REGOLE*/{
  "aggiornate": "2026-12-11",
  "anni": {
    "2026": {
      "confermato": true,
      "inps": { "minimale": 18808, "fissoArt": 4521.36, "fissoComm": 4611.64, "aliqArt": 24, "aliqComm": 24.48, "gs": 26.07,
                "fonte": "INPS, circolare 14/2026" },
      "limiteRicavi": 85000,
      "sogliaDipendente": 35000,
      "fonte": "Legge 190/2014 art. 1 c. 54-89; soglia lavoro dipendente 35.000 € per il 2026 (legge di bilancio 2026)"
    },
    "2027": {
      "confermato": false,
      "limiteRicavi": 85000,
      "sogliaDipendente": 30000,
      "nota": "I valori INPS 2027 escono con la circolare di gennaio-febbraio 2027: fino ad allora si usano quelli 2026. Il disegno di legge di bilancio 2027 (art. 9 c. 3, in Parlamento a dicembre 2026) porterebbe la soglia del lavoro dipendente a 35.000 € per il solo 2027 e il limite dei ricavi a 100.000 €: finche' non e' in Gazzetta si usano 30.000 e 85.000."
    }
  },
  "fisse": {
    "impostaStartUp": 5,
    "impostaOrdinaria": 15,
    "anniStartUp": 5,
    "ivaReverseCharge": 22,
    "accontoMinimo": 51.65,
    "accontoUnicaRata": 257.52,
    "limiteUscitaImmediata": 100000,
    "riduzioneInps": 35,
    "coefficienti": { "58.29.00": 67, "47.71.10": 40 },
    "scadenzeIvaTrimestre": { "1": "05-16", "2": "08-16", "3": "11-16", "4": "02-16 anno dopo" },
    "prorogaAgosto": "versamenti dal 1 al 20 agosto entro il 20 agosto",
    "feste": ["01-01", "01-06", "04-25", "05-01", "06-02", "08-15", "11-01", "12-08", "12-25", "12-26"]
  },
  "altro": {
    "cryptoAliquota": "33% dal 2026 (26% fino al 2025)",
    "forexAliquota": "26%"
  }
}/*FINE*/;
