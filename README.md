# OT-trafikanalys: Anomalidetektion i industriella styrsystem

Det har skett ett intrång mot vattenberedningsanläggningen. Pumpsatsningspunkten
hoppade plötsligt till 95 % mitt i natten. Men ingen operatör loggade in.
Er uppgift: bygg ett ML-system som hittar sådan avvikelse, och testa
sedan om ni kan lura er egen modell.

Det här projektet bygger direkt på Lab 2 OT-rangen i kursen. Där körde ni
Modbus-attacker mot en OpenPLC-vattenbehandlingsprocess och såg Suricata-larmen
lösa ut. Här tar ni samma typ av Modbus-registerdata och tränar en
anomalidetektor på den. Målet är att demonstrera både styrkan och svagheterna
hos statistiska baselinemodeller, och vad som händer när en angripare vet
hur modellen fungerar.

## Snabbstart

```bash
# Steg 1: skapa och aktivera en virtuell miljö
python3 -m venv venv && source venv/bin/activate && pip install -r requirements.txt

# Steg 2: träna modellen (skriver ut precision/recall och sparar model.joblib)
python train.py

# Steg 3: attackera modellen (visar FLAGGED -> MISSED-flippen)
python attack.py
```

Det är allt. Inga nedladdningar, inget nätverk, inget GPU-krav.

## Vad ni ska leverera

### G (godkänt)

- [ ] Modellen tränar och ger rimlig precision och recall (båda > 0.5)
- [ ] Ni kan köra `train.py` och `attack.py` utan fel
- [ ] Kort skriftlig dokumentation (200-400 ord): vad matar modellen in, hur den fungerar, vad ni mätte
- [ ] Ni har attackerat er egen modell och dokumenterat resultatet i SECURITY.md
- [ ] Ni demonstrerar projektet live (5 min per team)

### VG (väl godkänt)

Allt ovanstående, plus minst ett av följande:

- [ ] Jämförelse av minst två algoritmer (t.ex. IsolationForest vs. OneClassSVM vs. LocalOutlierFactor) med motiverad slutsats om vilken som passar bäst och varför
- [ ] Robusthetstest: systematisk utprovning av hur DRIFT_STEPS-parametern påverkar detektionsgraden, visa med en enkel tabell eller graf
- [ ] Integration: skicka larm till en SIEM/SOAR-liknande mottagare (t.ex. Wazuh syslog-inmatning, en webhook, eller ett eget larmformat på stdout som en pipeline kan konsumera)
- [ ] Ren reproducerbar kod: requirements.txt pinnade versioner, fixed seed överallt, README steg-för-steg som en ny person kan följa utan hjälp

## Roller i teamet

Dela upp så här (anpassa efter teamstorlek):

| Roll | Ansvar |
|---|---|
| Data | generate_data.py, feature engineering, riktig data om ni skalar upp |
| Modell | train.py, hyperparameter-tuning, metrikanalys |
| Attack / Säkerhet | attack.py, SECURITY.md, robusthetstest |
| Presentation | demo-skript, README, muntlig genomgång |

## Attackera er egen modell

Börja med att köra `attack.py` som det är. Det visar en UPPENBAR attack
(plötslig satspoint-spike) som modellen flaggar, och sedan en SMYGANDE variant
(gradvis drift) som undgår detektering trots att den når samma farliga värde.

Frågor att utforska vidare:

- Vad händer om ni ökar `DRIFT_STEPS`? När slutar modellen fånga driften?
- Kan ni konstruera en attack mot "stuck sensor"-anomalin på samma sätt?
- Hjälper det att öka träningsmängden? Att välja annan algoritm?

## Skala upp med riktig data

Syntetisk data är bra för att lära sig. Riktig data är bättre för examensarbeten.

**Offentliga datamängder:**

- **SWaT** (Secure Water Treatment): https://itrust.sutd.edu.sg/testbeds/secure-water-treatment-swat/
  Verklig PLC-data från en minivattenbehandlingsanläggning med injicerade attacker. Känt format.
- **BATADAL** (Battle of the Attack Detection Algorithms): https://www.batadal.net/
  Vattendistributionsnät, labellade attackperioder, CSV-format.

**Fånga er egen Modbus-trafik från Lab 2 OT-rangen:**

OT-rangen i kursen kanaliserar Modbus TCP på nätverket `br-ot` (10.0.50.0/24).
Med en Python-miljö på attackermaskinen kan ni använda `pyshark` eller `scapy`
för att spela in och tolka Modbus-paketen i realtid:

```python
# Exempel (kräver pyshark installerat)
import pyshark
cap = pyshark.LiveCapture(interface="eth0", bpf_filter="tcp port 502")
for pkt in cap.sniff_continuously():
    print(pkt)
```

Registervärden hittar ni i Modbus Function Code 3 (Read Holding Registers)
och FC 6 (Write Single Register), precis det som attack-demoskriptet på
rangen använder.

## Länk till portalen

Mer info, inlämning och frågor: **Grupprojekt-sidan i kursportalen**
(https://web-gilt-three-68.vercel.app/)
