# Ændringer

## 0.6.0 – 2026-12-03

- Bladr mellem månederne på ét kort: ny vælger `select.clever_energitillaeg_maaned` og ny sensor `sensor.clever_energitillaeg_valgt_maaned`, der viser den valgte måneds sats, dagsserie (`dage`), hjemmeladning, offentlig ladning (`ladninger`) og regnestykket med og uden Clever.
- Afsluttede måneder gemmes (op til 13), så de kan ses, efter at de ikke længere er "sidste måned". Sats og hjemmeladning gemmes, mens de er tilgængelige; offentlige ladninger læses altid fra de indtastede ladninger, så senere rettelser tæller med.
- Vælgeren står på indeværende måned efter genstart og følger kalenderen, når nyeste måned er valgt.
- Måneder fra før 0.6.0 har kun offentlig ladning (sats og hjemmeladning blev ikke gemt).
- README: kort-eksempel med pile til at bladre.

## 0.5.0 – 2026-11-09

- Virker også den anden vej: har du Clever, kan du tilføje offentlig ladning uden pris. "Uden Clever" regner den med den nye indstilling *Alternativ pris for offentlig ladning* (kr./kWh). Ladninger med pris (kvittering) bruger stadig kvitteringens beløb.
- Formular til DC-ladninger følger med integrationen: dato, kWh, pris, note og knapperne *Tilføj DC-ladning* og *Fortryd seneste DC-ladning*. Der skal ikke laves hjælpere eller scripts.
- README: forsyningsmålere i brugerfladen, hjemmeladningens pris og kort-eksempel til med/uden Clever, DC og formularen.
- `offentlig_ladning_betalt` tæller kun ladninger med pris. Nye attributter `energi_kwh_uden_pris` og `uden_clever`.

## 0.4.0 – 2026-11-09

- Offentlig ladning (fx DC-lynladning hos Tesla): handlingen `clever_energitillaeg.tilfoej_offentlig_ladning` med dato, kWh, betalt pris og note, og `clever_energitillaeg.fjern_offentlig_ladning`. Ladningerne gemmes og overlever genstart.
- Nye sensorer for denne og sidste måned: `offentlig_ladning` (kWh, med listen `ladninger`), `offentlig_ladning_betalt` (kr.), `foreloebigt_energitillaeg_offentlig_ladning` / `energitillaeg_sidste_maaned_offentlig_ladning` (med Clever: sats × kWh) og `offentlig_ladning_besparelse_med_clever` (betalt − med Clever).
- Sammenligning med og uden Clever (Clever One + Clever Power): `med_clever`, `uden_clever`, `forskel_med_clever` (+ `_sidste_maaned`). Nye indstillinger: Clever-abonnement (standard 849 kr./md.) og hjemmeladningens pris (sensor i kr. pr. måned eller fast kr./kWh).
- Nye sensorer `foreloebigt_energitillaeg_i_alt` og `energitillaeg_sidste_maaned_i_alt`: sats × (alle valgte energisensorer + offentlig ladning).

## 0.3.0 – 2026-11-07

- Dag for dag: attributten `dage` (dagsgennemsnit, måned-til-dato og sats efter hver dag) til grafer som Clevers.
- Ny sensor `sats_sidste_maaned` (beregnet for hele sidste måned) og `energitillaeg_sidste_maaned_<sensor>` (ud fra utility meterens `last_period`).
- Sidste og indeværende måned hentes i ét kald til Energinet.
- Sats og gennemsnit har `state_class: measurement`, så HA gemmer langtidsstatistik.
- README: ApexCharts-eksempel.

## 0.2.0 – 2026-11-06

- Flere energisensorer: hver valgt sensor får sit eget foreløbige energitillæg (`sensor.clever_energitillaeg_foreloebigt_energitillaeg_<sensor>`), opkaldt efter sensoren. Fravalgte sensorers tillæg fjernes.
- Opsætningen fra 0.1.0 (én energisensor) migreres automatisk; dens tillægsentitet bevares med historik.
- Helt på dansk: entitets-ID'er (`sensor.clever_energitillaeg_foreloebig_sats` osv.), navne uanset HA-sprog, attributter, status (ok/fejl/ingen_data), enheder kr./kWh og kr., README.
- Eksisterende 0.1.0-entiteter med de automatiske engelske ID'er omdøbes automatisk; historikken bevares. Selvvalgte ID'er røres ikke.
- Tillægssensoren har ikke længere device_class monetary (enheden er nu kr.).

## 0.1.0 – 2026-11-06

- First version: preliminary rate, national/DK1/DK2 averages, last fetch and optional preliminary surcharge.
- Verified against Clever's published rates 2025-10 to 2026-10 (13/13 equal).
