# Säkerhetsanalys av vår egen modell

**Team:**
**Datum:**

---

## Vilken attack testade vi?

Beskriv den attack ni valde att genomföra mot er modell.
Exempelfrågor att svara på:

- Var det en setpoint-spike, en gradvis drift, eller någonting annat?
- Hur konstruerade ni attacken: via `attack.py`, manuellt, eller med eget skript?
- Vilka feature-värden påverkades och hur?

*(Fyll i här)*

---

## Vad hände?

Beskriv vad detektorn gjorde.

- Flaggades attacken (FLAGGED) eller missades den (MISSED)?
- Vad var anomaly score för den uppenbara varianten vs. den smygande varianten?
- Vilka mått (precision, recall) såg ni för era specifika attackexempel?

*(Fyll i här)*

---

## Hur skulle ni försvara modellen?

Diskutera motåtgärder. Minst två förslag.

Exempel på vad ni kan diskutera:

- Skulle ett kortare detektionsfönster (rolling window) hjälpa eller stjälpa?
- Vad hjälper det med realtidslarm till Wazuh/SIEM när modellen missar?
- Kan ni kombinera statistisk detektion med regelbaserade gränsvärden (t.ex. "om setpoint > 80 % i mer än 10 s: larm") för att täcka blindfläckar?
- Hur påverkar mängden träningstid (coverage) robustheten?

*(Fyll i här)*

---

## Lärdom

En mening per teammedlem: vad tar du med dig från det här projektet?

*(Fyll i här)*
