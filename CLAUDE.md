# TestTrack – Übergabe für Claude

## Wer & was
- **Julian Peetz**, Lernender in der Schweiz. Schulprojekt «Projektauftrag: Meine eigene KI-App».
  **Präsentation mit Live-Demo am 19.01.2027.**
- **TestTrack** ist eine iPhone-Web-App (PWA) für Training, Ernährung, Supplements/TRT, Gesundheit und Blutwerte.
- Live: **https://tom1-maxy.github.io/TestTrack/**. Repo: **tom1-maxy/TestTrack**, Branch `main`. GitHub Pages baut automatisch aus `main`.

## Wie mit Julian arbeiten
- Immer **Deutsch mit Schweizer Schreibweise** («ss», nie «ß»). Kurz, einfach, Schritt für Schritt. Er nutzt fast nur das iPhone.
- **Design:** sehr clean, Apple-Stil, **babyblau (`--tint` #8ec5ff) auf Schwarz**. Keine überladenen Screens, wenig Text.
- **Er lädt nichts selbst hoch.** Claude pusht direkt auf `main`. Alte manuelle Uploads haben schon einmal neuere Versionen überschrieben.
- Nach jedem Release sagen: «App ganz schliessen und neu öffnen (wenn nötig zweimal).»
- Bei reinen Fragen («nur eine Frage, nichts ändern») nur antworten, nichts bauen.
- Ehrlich sagen, was nur simuliert getestet wurde (z.B. KI-Antworten, iPhone-Eigenheiten).

## Release-Ablauf
1. `index.html` ändern (eine Datei, CSS und JS inline).
2. In `sw.js` die Cache-Version hochzählen: `const CACHE = 'testtrack-vNN'`. Zuletzt **v94**.
   **CashTrack** (`finanz/`): eigene Version in `finanz/sw.js` (`const CACHE = 'finanz-vN'`, zuletzt **v13**) – nur hochzählen, wenn `finanz/` geändert wurde.
3. Testen (siehe unten). Dann committen und mit `git -c push.negotiate=true push origin main` pushen.
4. Deploy prüfen: `gh api "repos/tom1-maxy/TestTrack/actions/runs?event=dynamic&per_page=1" --jq '.workflow_runs[0]|.head_sha[:7]+" "+.status+" "+(.conclusion//"")'` (nur Pages-Läufe; die Push-Action läuft zusätzlich alle 5 Min.).
   Schlägt der Lauf wegen eines GitHub-Fehlers (5xx) fehl: `gh run rerun <id> -R tom1-maxy/TestTrack`.

## Dateien
- `index.html`: die ganze App (~330 KB).
- `sw.js`: network-first.
  - Fremde Adressen gehen direkt ins Netz (Ausnahme: Bilder).
  - Der Cache `testtrack-pdf` bleibt bei Updates erhalten.
- `manifest.webmanifest`, `apple-touch-icon.png`, `icon-192.png`, `icon-512.png` (Julians «TREN»-Hand-Icon, Links mit `?v=2`), `splash.jpg` (Handy, Kontaktpunkt 0.598/0.487), `splash-pc.jpg` (1672×941, ab 900 px und Querformat, Kontaktpunkt 0.533/0.516; Wahl über `PCV` in `splash()`).
- `pdfjs.js` + `pdfjs-worker.js`: pdf.js (legacy). Fallback: jsDelivr, im Cache `testtrack-pdf` für offline.
- `tools/smoke.py`: schneller Browser-Test (siehe unten).
- `finanz/`: die Finanz-App **CashTrack** (siehe eigener Abschnitt). `tools/fin_sync_test.py` = Sync-Test dafür.
- `tools/push/` (`send.mjs`, `logic.mjs`, `test_logic.mjs`, `package.json`) + `.github/workflows/push.yml`: Push-Sender, läuft alle 5 Min. (GitHub-Cron, oft verspätet). Secret (Julian setzt es im GitHub-Web, Claude hat keinen Zugriff auf Actions-Secrets): nur `FIREBASE_SA` (Service-Account-JSON). VAPID-Schlüssel erzeugt der Sender selbst in `server/vapid` (für Apps per Regeln nicht lesbar) und legt den öffentlichen Teil in `users/{uid}/push/vapid` für jedes Konto ab. Ohne Secret beendet sich der Lauf ohne Fehler. Lokal testen: `node tools/push/test_logic.mjs`.

## Architektur (index.html)
- **Daten:** `localStorage['testtrack-v1']` → Objekt `S`, mit `migrate()` und `save()`.
  - **Bestehende Daten nie kaputt machen.** Neue Felder optional oder lazy anlegen, z.B. `S.shakes||(S.shakes=[])`.
  - KI-Schlüssel separat in `localStorage['testtrack-ai-key']`, nicht im Backup.
  - Blutbild-Originale in IndexedDB `testtrack-files`.
- **Aktionen:** Objekt `A` mit `data-act` (delegiert). Formularwerte über `#id`.
- **Seiten:** `go('home'|'training'|'meals'|'supps'|'health'|'settings')`.
  - Inhalt scrollt in `main` (fixed, `SCR()`). Kopf `.top` ist fixed, Tab-Leiste `.nav` fixed.
- **Sheets:** `openSheet(titel, html)` und `closeSheet()`.
  - Direkte `<label>`-Kinder werden automatisch zu `.fgroup` gruppiert.
  - Der Primär-Button in `.sheet-actions` wandert in die Navigationsleiste. Bei mehr als 11 Zeichen heisst er dort «Weiter».
  - Eigene Knöpfe im Inhalt kommen in `.sh-act`.
- **Hilfsfunktionen:**
  - `toast(text, fn, label, ms)` zeigt einen Toast mit optionalem Aktionsknopf.
  - Weitere: `esc`, `fmt`, `fr`, `num`, `nm`, `iso`, `parse`, `addDays`, `short`, `dmy`, `DS/DAYS/MONTHS`, `ico(name)`, `sq(icon,color)`, `CHEV`, `tog()`, `barsSvg(bk,'v','p',col)` (pro Balken `c`/`pc` als Farbe).
- **iPhone-Eigenheiten (nicht kaputt machen):**
  - `html{height:calc(100% + env(safe-area-inset-top))}`: Korrektur für Homescreen-Apps, sonst erscheint ein schwarzer Balken unten.
  - `.nav::after`: verlängert die Leiste nach unten.
  - Scroll-Balken ausgeblendet (`scrollbar-width:none`, `main` ist der Scroll-Container).
  - Zahlenfelder: Cursor springt beim Antippen ans Ende.
  - Zoom und Textauswahl sind deaktiviert.
  - Kamera: Der Live-Scanner hält den Stream 60 s offen, damit iOS nicht jedes Mal neu fragt.
  - **PC-Ansicht ab 900 px** (CSS-Block «PC / grosser Bildschirm», nur `@media (min-width:900px)`): `.nav` wird Seitenleiste links (236 px) mit `.nav-logo` und `.nav-set` (Einstellungen; am Handy ausgeblendet, Selektoren `body .nav …` wegen Spezifität), `main`/`.top` rechts daneben, Inhalt max. 720 px mittig, Sheets als zentrierter Dialog (opacity/visibility statt translateY), Hover-Effekte. Am iPhone ändert sich nichts.
  - **Kein Aufblitzen beim Start:** `<div id="boot">` (schwarz, z-index 200) direkt nach `<body>` deckt ab dem ersten Bild ab; `splash()` entfernt es (`unboot()`), Sicherheits-Timeout 5 s.

## Funktionen (Stand 03.12.2026)
- **Start immer leer** (seit v79): Neue Geräte/Browser bekommen `emptyState()` (nur leere Mahlzeiten-Plätze). Kein «Mit Beispieldaten» mehr im Onboarding; nicht fertig eingerichteter Zustand wird beim Laden geleert. Beispieldaten (`defaults()`) nur noch mit `?demo`. Onboarding deckt am PC auch die Seitenleiste ab. **Onboarding in 2 Schritten** (v80): `#onb1` Anmelden / Konto erstellen (`sync-open`) / «Ohne Konto starten» (`onb-step` → `onbStep2()`), `#onb2` Profil (Grösse, Gewicht, Geburtsdatum, Sicherung laden). Nach Login mit leerem Konto geht es zu `#onb2`. Bereits eingerichtete Browser mit Beispieldaten: Einstellungen → «Alles löschen & leer starten».
- **Statistik-Zeiträume = Kalender** (seit v82): überall Woche Mo–So, Monat ab dem 1., Jahr ab 1. Januar. `periodBounds(mode)`, `rangeOf(mode,full)` (ohne `full` nur bis heute für Kennzahlen, mit `full` inkl. kommende Tage für Diagramme), `yearMonths()`. Genutzt von `seriesOf`, `trData`, `statData`, Gesundheit, PDFs. Ernährung hatte schon eigene Kalender-Logik (`nuRange`).
- **Präsentations-Modus** (v83): Einstellungen → «Präsentations-Modus» (`pres-on`) setzt `localStorage['testtrack-pres']='1'`; dann `PRES=true`, `DEMO=true` und `KEY='testtrack-demo'` (eigener Speicher, frische Beispieldaten, Sync aus, Splash an, keine Backup-Karte). «Präsentation beenden» (`pres-off`) oben in den Einstellungen. Auch `?demo` nutzt jetzt `testtrack-demo` – echte Daten (`testtrack-v1`) werden im Demo nie angefasst.
- **Training mit Gewichten** (v83): `trainLogSheet` hat «Übungen & Gewichte» (`#tl-ex`, `tlExRow`, `tlx-add`/`tlx-del`), vorbelegt aus dem Plan (`planEx`) und letztem Gewicht (`lastEx`). Gespeichert `S.trainLog[ds].ex=[{n,s,r,kg}]`. Fortschritt `exProgress()`/`exProgRows()` in der Trainings-Statistik und als «Fortschritt» (Top 3) auf der Trainingsseite; Detail `ex-prog` mit `lineSvg`. Achtung: `exRow`/`ex-add` gehören zum Plan-Editor.
- **Wochenrückblick** (v83): `weekFacts(ws)`, `localReview()` (ohne KI), `REVIEW_PROMPT` → `aiCall(key,[],…)`, gespeichert in `S.reviews[ws]={title,points,tip,t}`. Sheet `reviewSheet(ws)` mit KW-Navigation (`rv-nav`), Knopf `rv-ai`. Karte in der Übersicht, solange `S.reviewSeen!==lastWs()`. Zeile in Gesundheit.
- **Zusammenhänge** (v83): `corrSheet()` (letzte 60 Tage): Schlaf→Energie, Koffein(Vortag)→Schlaf, Schlaf→Stress (Streudiagramm `scatterSvg` + `pearson`), Training→Energie/Schlaf am Folgetag (Balken). Ab 5 Tagen. Demo-Daten sind dafür korreliert (`sampleHistory`).
- **Mahlzeit per Foto** (v83): «Foto» in «Essen hinzufügen» (`#meal-photo`) → `mealPhoto(file)` → `MEAL_PROMPT` → füllt das «Neu eintragen»-Formular (pro Portion, editierbar) mit Hinweis `.ai-meal` (Bild, Bestandteile, Sicherheit). Ohne KI-Schlüssel Hinweis.
- **Mit KI eintragen (Text)** (v87): In «Essen hinzufügen» grosser Knopf `.ai-big` (`ai-food`) und in der Suche die Zeile «Mit KI schätzen» (`ai-food-q`, nimmt den Suchtext). `aiTextSheet(pre)` (Textfeld `#ai-desc`, Beispiel-Chips `ai-ex`) → `aiFoodText(desc)` mit `MEAL_TEXT_PROMPT` (`aiCall(key,[],…)`) → `aiFoodForm(j,thumb,desc)` füllt «Neu eintragen» (pro Portion, editierbar, Bestandteile mit kcal, Annahme `note`). Knöpfe «So eintragen» (`ai-food-direct` = food-new-go + food-save, 1 Portion, Mahlzeit aus `mealCtx`) und «Neu beschreiben». `mealPhoto` nutzt dieselbe `aiFoodForm`.
- **Push-Mitteilungen** (v84): Einstellungen → «Mitteilungen» (Sheet `A.notif`, oben Push, unten optional Kalender-Datei). `pushEnable()` (nur mit Konto; iPhone nur als Home-Bildschirm-App, iOS ≥16.4) liest den VAPID-Schlüssel aus `users/{uid}/push/vapid` (fehlt er noch → «in 15 Min. nochmals»), abonniert damit und speichert `users/{uid}/push/sub_{dev}`; Gerätezustand in `localStorage['testtrack-push']` (`on`, `dev`). `buildPushPlan()` berechnet die nächsten 14 Tage (Einnahmen gruppiert pro Uhrzeit ohne bereits abgehakte, Vorabend Injektionen, Training, Morgen-Übersicht `n.morning`/`n.morningTime` inkl. Lager-Warnungen, Wiegetag, Blutdruck, Montag Wochenrückblick) → `users/{uid}/push/plan` (`pushUpload`, nach `save()` per `pushDirty`, beim Start und Zurückkehren). «Test senden» schreibt `push/test`. `sw.js`: `push` → `showNotification` + Nachricht an offene App (Toast), `notificationclick` öffnet die App. Abmelden meldet auch Push ab. Die Action merkt sich Gesendetes in `push/state`. Plan läuft 14 Tage – App mindestens alle 2 Wochen öffnen.
- **Injektionsstellen** (v86): `SITES` (Po/Oberschenkel/Schulter/Bauch je links/rechts), aktive Stellen `S.sites` (`sitesOn()`), Verlauf `S.inj=[{id,ds,occ,stockId,site,t}]`. Nach dem Abhaken einer Vial-Einnahme öffnet `siteSheet(ds,occ)` (abschaltbar `S.siteAsk`), Vorschlag `nextSite()` = am längsten nicht benutzte Stelle. Checkliste zeigt «nächste Stelle» bzw. gewählte Stelle; Einnahme-Popup Zeile «Injektionsstelle» (`site-open`). Rückgängig entfernt den Eintrag. `site-cfg` = Stellen wählen.
- **Arzt-Bericht** (v86): Gesundheit → «Arzt-Bericht (PDF)» (`doctorSheet`, Zeitraum 1/3/6/12 Monate `drMonths`) → `doctorReport(months)`: Person/BMI, Pläne mit Einnahmetreue, Injektionen mit Stellen, bis 4 Blutbefunde nebeneinander (hoch/tief), Blutdruck, Gewicht, Befinden. PDF-Schrift kann keine Pfeile – nur WinAnsi-Zeichen verwenden.
- **Einführung** (v86): 4 Folien `INTRO`/`showIntro()` beim ersten Start über dem Onboarding (nicht im Demo), später Einstellungen → «Einführung ansehen». Flag `localStorage['testtrack-intro']`.
- **Animationen** (v86): Diagramm-Balken (`data-g`) und Linien (`data-dr`) animieren nur noch über `replayCharts()` – beim Seitenwechsel (`replay`) und beim Öffnen eines Fensters (`openSheet`), nicht beim stillen Neuzeichnen (Entsperren, Minuten-Takt, Speichern). Splash (seit v91): wird nur übersprungen, wenn im gleichen Durchgang neu geladen wird (`sessionStorage['testtrack-sess']`, z.B. iOS lädt nach dem Entsperren neu) oder die App vor <60 s offen war (`testtrack-active`); nach «App ganz schliessen» kommt er wieder. (v92: das Vor-Dekodieren mit `img.decode` aus v91 wurde entfernt – am iPhone blieb der Bildschirm dabei 5 s schwarz. Splash-Code nicht umbauen!) **Sync (`syncStart`) erst nach dem Splash** (im `splash`-Callback +700 ms), weil das Laden des Firebase-SDKs sonst die Animation ruckeln lässt. `S.ttSum` wird über `ttSumSet()` (nur bei Änderung, mit Zeitstempel `t`) gleich beim Start vor `render` gesetzt und mit dem ersten `syncPush` gesendet (v93). **v94:** `sw.js` liefert `splash.jpg`/`splash-pc.jpg`/Icons **cache-first** (vorher network-first → Bild kam verspätet = Flackern) + `<link rel=preload>` im Kopf. CashTrack: `syncStart` nach 1.2 s per `requestIdleCallback`, `ttRun` zeichnet nur bei Änderungen neu.
- **Übersicht:**
  - Trainingskarte mit Wochenleiste Mo–So: hellblau = trainiert, **rot = verpasst**, **dunkelblau (#2f5bd3) = nachgeholt am Restday**.
  - Ringe für Supplements, Wasser und Kalorien.
  - Warnkarte «Bitte nachbestellen», Backup-Erinnerung, Konto-Knopf.
- **Training:**
  - Mehrere Pläne, ein aktiver Plan.
  - «Training abschliessen» öffnet `trainLogSheet(ds)`: Titel, Chips und Notizen. Gespeichert in `S.trainLog[ds]={t,note,extra?}`.
  - Statistik Woche (Kalenderwoche Mo–So) / Monat / Jahr, plus PDF.
- **Ernährung:**
  - Frühstück, Mittagessen, Abendessen und eingefügte Mahlzeiten (`S.meals`: on all/train/rest/once, date/from/to). Ziele für Trainingstag und Restday.
  - Mit ✓ «wie geplant gegessen» abhaken.
  - Wasser in ml/cl/dl/l.
  - Lebensmittel-Bibliothek `S.foods` plus **Offline-Grunddatenbank** `BASE_DB` mit ~220 Richtwerten. Open Food Facts für Barcodes.
  - **Shakes:** `S.shakes`, `S.shakePlan`; Baukasten `shakeBuilder`; nur heute, täglich oder Zeitraum; speichern, auslassen, aus dem Plan nehmen.
  - **Shake-Zutaten einheitlich in g/ml** (`shAdd`): keine Becher/EL/Glas; nur Stückfrüchte (`PIECE`) bekommen klein/normal/gross. Alte gespeicherte Rezepte bleiben unverändert.
  - **Gespeicherte Shakes:** öffnen = Änderungen nur für dieses Mal (Rezept bleibt); Knopf «Rezept dauerhaft ändern» (`sh-recipe-save`); ✓ in «Meine Shakes» = so getrunken (`shake-quick`). Der alte Schalter `sh-upd` ist weg.
  - **Scanner** (`liveScan(title,cb,extra,back)`): rechts «Abbrechen» (`scan-back`) führt zurück (Shake-Entwurf, Mahlzeit, Lebensmittel-Suche, Lager-Formular).
  - **Shake → Wasser:** flüssige Zutaten (`unit:'ml'`) × Wasseranteil (`WFRAC`, Milch 0.9, Wasser 1, Saft 0.88 …) → Wasser-Log mit `eid` (`eatWater`, läuft über `eatStock`); Ändern/Löschen passt an. Anzeige 💧 im Shake-Total.
  - **Tagesziele** (`A.goals`, `S.goals.train/rest`): Ziele aus `MAC` plus **Höchstwerte** `LIM` (gesättigte Fette `satfat`, Zucker `sugar`). Übersicht zeigt Höchstwerte unter den Makros (`.mc-lim`, orange ab 85 %, rot darüber); Ballaststoffe als «mind.».
  - Statistik nach KW Mo–So mit PDF.
- **Supplements / Lager:**
  - Formen vial/tabs/caps/chew (Toffees)/powder/liquid/other.
  - Zubehör: `a-syringe` (ganze Spritze mit Nadel), `a-barrel` (Aufziehspritze ohne Nadel), `a-needle` (Nadel/Kanüle), `a-other`. Auswahl als Kacheln (`ATYPES`), Volumen-Schnellwahl 0.5–10 ml, im Lager nach Kategorie gruppiert (`ACC_GROUPS`, `accType`). Auch als **einzelne Stück** (`container:'Stück'`, `perUnit:1`).
  - **Nadellänge in mm oder Inch** (`#f-nmu`, Chips ½"–1½" `nin`): intern immer `nmm` (mm); bei Inch zusätzlich `nUnit:'in'`, `nIn`. Anzeige `nmmTxt()` z.B. `1½" (38.1 mm)`; `parseInch` versteht 0.5, 1/2, 1 1/2, ½.
  - Eigene Warngrenze `warnPcs`. Nach dem Abhaken Zubehör anpassen (`accAdjSheet`).
  - Menge pro Stück mit Einheit (`strengthAmt`/`strengthUnit`: mg/µg/g/IE; `strength` intern in mg).
  - Preise, +1, Konto (neu aufgebraucht in Orange → Lager → Verbraucht), Verbraucht/Verlust.
  - **Geschenkt/gratis:** Schalter `f-gift` / `r-gift` → `it.gift`, Preis 0; Karte zeigt «Geschenkt». Bezahltes Nachfüllen entfernt `gift`.
  - Neues Lager-Item ohne Anzahl wird nicht gespeichert (Hinweis auf «Einzelne Stück»). In «Verbraucht» Zeile antippen = `st-edit`.
  - «Insgesamt gekauft» darf leer bleiben (`noBought:true`, Feld bleibt beim Bearbeiten leer; `bought` intern = max(alt, aufgerundete Anzahl)). «Zubehör pro Einnahme» zeigt nur Zubehör mit Bestand oder schon zugewiesenes.
  - **Füllstand-Balken** `stockLevel(it)` = min(Anteil von letzter Füllung `fullQty` bzw. angebrochener Packung, Anteil bis Warngrenze `warnPcs`/`warnAt`). `fullQty` wird bei bekanntem «Insgesamt gekauft», Nachfüllen und +1 gesetzt.
  - **Suche im Lager** (`#st-q`, `stSearch()`, `normQ`): filtert Karten über `data-q` (Name, Art, Beschreibung), Gruppen `.stg`, Treffer aus «Verbraucht» (`.st-used`), Suchtext bleibt in `window.__stq` beim Neu-Rendern.
  - **«Verbraucht»-Feld im Lager-Sheet** (`#f-used` + Einheit `#f-usedu`: Inhalts-Einheit / Einnahmen bzw. Injektionen / Behälter; `usedOpts`, `usedCont`, `usedPrev`): zieht beim Speichern von der Anzahl ab → erscheint in Verbraucht als «angebrochen» (auch ohne Preis).
  - Bruchteil-Chips «Noch da: voll/¾/½/⅓/¼» (`st-frac`) füllen «Verbraucht» in Behältern. Lager-Seite ohne Scan-Zeile (Scannen über + oben rechts), Suche direkt unter den Kacheln.
  - **Lager → Ernährung:** `stockUsable()` (ohne Zubehör/Vials), `stockFood()` (Nährwerte aus `S.foods` per Code/Name), `eatStock(entry,±1)` zieht ab/gibt zurück. Shake: Chips «Aus dem Lager» (`ing-stock`, Item mit `stockId`), Abzug bei sh-drink/shake-drink/sh-entry-save/eat-del. Mahlzeit: Knopf «Aus dem Lager» (`stock-use` → `stock-use2` → `stock-use-go`, Eintrag `kind:'stock'`).
  - **Reichweite bei Pulver/Flüssig** zusätzlich in Gramm/ml (`range:'amt'`) oder Servings (`range:'srv'`, `it.srv` = g pro Serving). `rangeW()`, `rangeOpts()`/`rangeSync()`; «Warnen ab» gilt in der gewählten Einheit (Standard: 10 % einer Packung bzw. 5 Servings).
  - **Reihenfolge im Lager:** lange drücken (450 ms) und ziehen (`lpStart`/`drStart`/`drMove`/`drEnd`, Touch + Maus), nur innerhalb der Gruppe `.stg`; Reihenfolge = Position in `S.stock`. Karten tragen `data-sid`. Weiche Animation: FLIP mit `el.animate` in `drPlace`, Auto-Scroll per rAF (`drTick`), Drop gleitet an den Platz und speichert leise (ohne `render()`, kein Flackern). Allgemein: Elemente mit `data-drag` (`stock`|`sch`) + `data-did`, Gruppe = Elternelement, Platzhalter unsichtbar. **Heute:** Checkliste und «Meine Supplements» verschiebbar → ordnet `S.schedule` um und setzt `S.schManual` (dann Reihenfolge statt Uhrzeit-Sortierung).
  - **Neu leer ausblenden:** Kachel «N neu leer» im Lager mit ✕ (`used-clear`), in Konto/Verbraucht ✕ (`konto-seen`). Logik in `freshUsed()`/`freshCount()`. Nur Einträge aus echten Einnahmen (`noteQty`) gelten als neu; `syncEmptied` legt sie als `seen:true` an.
  - **Barcode:** Open Food Facts, Open Products Facts, Open Beauty Facts und UPCitemdb parallel; Cache in `S.suppLib`. Ohne Treffer geht es direkt zur Foto-Erkennung.
  - **Foto-Erkennung:** KI (siehe unten), sonst Tesseract.js mit zwei Durchgängen (`parseLabel`).
  - **Einnahme-Popup** (`A.occ`, «Heute»): Kopf antippen = `sch-edit`; Abschnitt «Zubehör pro Einnahme» mit −/+ (`occAccHtml`, `occ-acc`, speichert direkt in `s.acc`) und «Neues Zubehör anlegen» (`data-then="occ:ds:id"` → zurück ins Popup).
  - **Kalender** zeigt oben nur den nächsten Tag mit Einnahmen (ab morgen), alle Einnahmen nach Uhrzeit (`nextDay()`).
- **Konto & Sync (Firebase, seit v76):** Einstellungen → oberste Zeile «Konto & Sync» (`syncSheet`), im Onboarding «Schon ein Konto? Anmelden». SDK 10.12.2 per `import()` von gstatic, erst geladen wenn nötig (`fbLoad`). Daten: jeder Top-Level-Schlüssel von `S` als JSON-Text in `users/{uid}/tt/k_{key}_{i}` (Teile à 300'000 Zeichen), `users/{uid}/tt/meta` = `{k:{key:{t,n,del}}}`. localStorage bleibt Quelle; Sync-Zustand in `localStorage['testtrack-sync']` (uid, email, h=Hashes, t, n). `save()` → `syncDirty()` (2.5 s) → `syncPush()`; `syncPull()` beim Start (`syncStart`) und beim Zurückkehren in die App (max. alle 15 s). Pro Schlüssel gewinnt die neuere Änderung; lokal ungesicherte Änderungen werden beim Pull nicht überschrieben. Erstes Login: Konto leer → Gerät hochladen; Gerät leer/Onboarding → Konto laden; beide haben Daten → Auswahl (`syncChooseSheet`). Vorher Kopie in `localStorage['testtrack-v1-vor-sync']`. **Abmelden = Gerät leeren** (v81, `syncOut()`): zuerst `syncPush()` (bei Fehler Nachfrage), dann signOut, alle `localStorage`-Schlüssel `testtrack*`, sessionStorage und IndexedDB `testtrack-files` löschen, `window.__wipe` blockiert `save()`, Neuladen → Onboarding. **Im Demo-Modus (`?demo`) ist Sync aus.** Blutbild-Originale (IndexedDB) werden nicht synchronisiert. Test: `python3 tools/sync_test.py` (Mock in `tools/mockfb`, kein echtes Firebase aus der Sandbox erreichbar).
- **Gesundheit:**
  - **Morgen-Check** (`mcMaybe`/`mcShow`, Overlay `#mc`, CSS-Klassen `mck-*` – nicht `mc-*`, das ist der Kalorien-Ring): ab 05:00 beim ersten Öffnen (Start nach Splash + `visibilitychange`). Schlaf (Bett/Aufstehen/Qualität), Energie, Stress, Muskelkater (inkl. «Kein Muskelkater» = `lvl:0`, Eintrag `mc:true`), Gewicht optional. Speichert in die normalen Tracker (`HL('sleep'|'mood'|'soreness')`, `S.weights`). `S.mcDay` = erledigt, `S.mcSkip` = mit ✕ verschoben → Karte «Morgen-Check offen» in der Übersicht. Schalter in den Einstellungen (`S.mcheck`, Standard an).
  - Wasser, Koffein, Schlaf (Bett- und Aufstehzeit, Dauer wird berechnet, Qualität), Gewicht, Stimmung, Gewohnheiten.
  - **Blutwerte:** PDF oder Foto. Die KI liest Datum, Labor und alle Werte (`BLOOD_PROMPT`, `bloodFromAI`), sonst pdf.js-Textparser (`parseLab`). Vergleich mit dem Vorbefund, Protokoll-PDF, Verlauf pro Wert.
- **KI-Erkennung:** Einstellungen → KI-Erkennung. Der Schlüssel bleibt auf dem Gerät.
  - Google Gemini: gratis, Schlüssel beginnt mit `AQ.` oder `AIza`, wird im Header `x-goog-api-key` gesendet.
  - Claude: `sk-ant-`, mit Header `anthropic-dangerous-direct-browser-access`.
  - `aiCall(key, media, prompt, maxTok)` versucht bei 5xx oder Überlastung automatisch weitere Modelle. **Gemini-Modelle dynamisch** (v88): `gemModels(key)` fragt `GET /v1beta/models` ab (24 h gemerkt in `localStorage['testtrack-ai-models']`), nimmt Flash-Modelle (ohne image/tts/live …; erst stabil, dann lite, neueste Version zuerst), danach Fallback `GEM_FALLBACK` (3.x). Grund: Neue Schlüssel (Dez. 2026) dürfen Gemini 2.5 nicht mehr nutzen, 2.0 ist abgeschaltet. 403/400 mit «model/not available» und 429 mit «limit: 0» → nächstes Modell. **Tempo (v94):** `generationConfig.thinkingConfig` = `{thinkingLevel:'minimal'}` (3.x) bzw. `{thinkingBudget:0}` (2.5); kennt ein Modell das nicht (400 mit «thinking»), nochmals ohne. Pro Modell Zeitlimit 25 s (mit Bild 40 s) per `AbortController`, dann nächstes Modell. Julian nutzt **Gemini** (Gratis-Zugang, ab und zu überlastet). Der KI-Schlüssel ist pro Gerät (am PC separat eingetragen).

## CashTrack – Finanz-App (seit 04.12.2026, `finanz/`)
- Live: **https://tom1-maxy.github.io/TestTrack/finanz/**. Eigene PWA (eigenes `manifest`, `sw.js` mit Scope `finanz/`, Icons «CHF»-Münze). Gleicher Stil: der **ganze TestTrack-CSS-Block wurde 1:1 kopiert**, danach eigener Block «CashTrack». Wird TestTrack-CSS geändert, ändert sich CashTrack nicht automatisch.
- Aufbau wie TestTrack: eine Datei `finanz/index.html`, Daten `localStorage['finanz-v1']` → Objekt `F` (`migrate`, `save` → `render`), Aktionen `A` mit `data-act`, `openSheet`/`closeSheet`, `toast`, `go('home'|'tx'|'budget'|'subs'|'settings')`.
- `F = {tx:[{id,ds,amt,type:'out'|'in',cat,note,src?:'tt'|'sub',ref?,edited?,t?}], subs:[{id,name,amt,type,cat,every:'m'|'y'|'w',start,end?,upto}], budget:{total?,cats:{cat:CHF}}, tt:{on,from,map,last}, ttNew, welcomed, lastBackup}`. Beträge immer positiv, Richtung über `type`. Kategorien fest in `CATS` (`OUT`/`IN`).
- **Fixkosten:** `subsRun()` (bei jedem `render`) trägt fällige Zahlungen als Buchung ein (`id='s_'+subId+'_'+ds`), `upto` = bis wann erledigt. Neue Fixkosten zahlen erst ab dem 1. des laufenden Monats nach. `dueRest(m)` = noch fällig im Monat.
- **Budget:** pro Kategorie + optional Gesamtbudget (`budTotal()`: sonst Summe der Kategorien). Farben wie TestTrack (orange ab 85 %, rot darüber). Karte «Budget überschritten» in der Übersicht.
- **TestTrack → CashTrack:** TestTrack führt seit v89 `S.buys=[{id,ds,t,stockId,name,amt,n}]` (`buysSync()` in `save()`, Ausgangsstand `it.bc`/`it.bn` pro Artikel, in `migrate()` gesetzt; neue Artikel `bc:0`). Kosten-Erhöhung = Kauf, Senkung (Rückgängig) = letzte Käufe kürzen. CashTrack holt die Käufe mit `ttFetch()` aus `users/{uid}/tt/k_buys_*` (angemeldet) bzw. aus `localStorage['testtrack-v1']` (gleicher Browser) → `ttImport()`: Ausgabe «Gesundheit», `id='t_'+buyId`, ab `F.tt.from`; selbst gelöscht → `map[id]='x'` (kommt nicht wieder); selbst geändert → `edited`. Läuft beim Start, beim Zurückkehren (max. alle 15 s) und mit «Jetzt abgleichen».
- **Gesundheits-Übersicht** (v90 / CashTrack v2): TestTrack speichert bei jedem `save()` `S.ttSum = ttSumCalc()` = `{total, lager, used, monthly, items:[{n,k,c,m,q}], since}` (gleiche Rechnung wie das Konto-Sheet). CashTrack holt es mit den Käufen (`k_ttSum_*`) → `F.ttSum`. Anzeige: Kachel «Gesundheit» (Übersicht), Fenster `healthSheet()`, Zeile «Supplements & Medizin» in den Fixkosten (`ttMonthly()`, zählt in `fixMonth()`, aber **keine Buchung** – gebucht werden nur echte Käufe, sonst doppelt).
- **Lohn** (CashTrack v4): Lohn = Fixkosten mit `type:'in', cat:'salary'` (`isLohn`), zusätzlich `gross`, `ded:[{n,v,u:'%'|'CHF'}]` (frei wählbare Abzüge, Vorlage `DED_DEF`; altes Objekt-Format wird in `dedList()` umgewandelt; Prozent-Abzüge auf 5 Rappen gerundet `r05`, wie auf Lohnabrechnungen), `amt` = Netto (`netOf`), `l13` = 13. Monatslohn (Buchung `s_{id}_13_{Jahr}` im Dezember am Zahltag, 13. Lohn wird in `perMonth` NICHT verteilt (v9), in der Planung separat «Im Dezember zusätzlich»). Fenster `lohnSheet()`, mehrere Löhne möglich, Abschnitt «Lohn» in Fixkosten, Karte «Lohn eintragen» in der Übersicht. Änderung gilt ab nächster Zahlung.
- **Regelmässige Einnahmen** (v6): in Fixkosten Abschnitt «Weitere Einnahmen» mit Zeile «Regelmässige Einnahme» (`inc-new` → `subSheet(null,{type:'in',cat:'family',every:'w',start:nächster Montag})`), neue Einnahme-Kategorie `family` («Eltern & Familie»).
- **Seite «Planung»** (v7, früher «Fixkosten», id bleibt `subs`): oben Rechnung Einnahmen − Fixkosten = **Frei pro Monat** (alles per `perMonth` auf Monat umgerechnet, inkl. TestTrack-Monatskosten), optional minus Budget = zum Sparen. Listen «Einnahmen» und «Fixkosten» mit «jeden Montag / jeden Monat am 25.» (`whenTxt`) und Betrag mit «/ Woche|Monat|Jahr» (`perTxt`). + oben → Auswahl Lohn / Andere Einnahme / Fixkosten (`plan-add`). Übersicht-Kachel «Planung» zeigt frei pro Monat.
- **Übersicht «Dein Monat»** (v8): `monthPlan(m)` = gebuchte Buchungen des Monats + noch kommende Zahlungen aus der Planung (inkl. 13. Lohn); Budgets gelten als Mindestplan pro Kategorie. Gruppen: Einnahmen, Fixkosten (Planung ausser Alltag), Gesundheit, Alltag (`ALLTAG` = food/fun/shop), Sonstiges → «Bleibt zum Sparen / Investieren» + Balken bisher/geplant. Darunter «Wofür ausgegeben» (Kategorien des Monats mit Budget-Balken), Kacheln Budget + Verlauf, letzte Buchungen. Kein «Saldo» mehr.
- **Wiederholung** (v8): `every` zusätzlich `'d'` (täglich) und `'wd'` (Wochentage `s.days=[0..6]`, Mo=0; Auswahl `#sb-days`), `daysTxt()` z.B. «Di–Fr». Für unterschiedliche Beträge (Mo 15, Di–Fr 10) zwei Einträge.
- **Budget Gesundheit automatisch** (v8): `budCats()` setzt `health` = TestTrack-Monatskosten, wenn kein eigenes (`healthAuto()`); `budTotal()` zählt das nur mit, wenn es eigene Budgets gibt.
- **Fenster wegwischen** (v8): Touch nach unten an der Kopfzeile bzw. ganz oben (> 110 px) schliesst.
- **Konten & Sparen** (v10): `F.acc={priv:{v,ds,t},spar:{v,ds,t}}` = einmal eingegebener Stand (`accSheet`), `balances()` rechnet alle Buchungen danach dazu (Privatkonto: Einnahmen − Ausgaben; Sparkonto: Kategorie `save` +, `fromsave` −). `save`/`fromsave` zählen in `sums()` nicht als Ausgabe/Einnahme. Übersicht oben zwei Kacheln Privatkonto/Sparkonto (`.acc-g`), in «Dein Monat» Zeile «Aufs Sparkonto» und Schluss «Noch frei für Freizeit & Co.».
- **Schulden** (v11/v12): `F.debts=[{id,name,dir:'they'|'me',src,items:[{id,amt,note,ds,src:'priv'|'spar'|'none',paid?}]}]`. Person = «Ordner»: `personSheet` mit Schnell-Eingabe (`.dq`, Enter = hinzufügen, `dq-add`), kein Datum sichtbar. «Woher kam das Geld?» (`SRC`, `srcSeg`): Privatkonto / Sparkonto / Schon abgezogen (nichts buchen). `debtLend` bucht `dl_{id}`, Abhaken `debtPay` bucht `d_{id}` (Kategorie `debt`, `acc:'spar'` = Sparkonto; zählt nicht in `sums`/`monthPlan`).
- **v12 sonst:** regelmässige Ausgaben mit «Zählt zu Fixkosten/Alltag» (`s.grp`, Buchungen erben `grp`, `monthPlan` nutzt es). Neue regelmässige Ausgaben brauchen «Nächste Zahlung am» (kein Standard = heute mehr, sonst sofort gebucht). Buchungen: Abschnitt «Demnächst – automatisch» (`upcoming(m)`), antippen → «Diesmal auslassen» (`s.skip=[ds]`); gebuchte Auto-Buchung → «Ist nicht angefallen». Einnahmen zeigen «inkl. 13. Lohn» (`P.in13`).
- **Sparziele** (v12): `F.goals=[{id,name,target,saved0,start,end,auto,day,subId}]`, Karte «Sparziele» in der Übersicht (`goalsHome`), `goalSheet` mit Vorlagen (Auto 10'000 …), Sparplan = regelmässige Ausgabe `cat:'save'`, `goal:id` (`goalPlanSync`); `goalsTick()` passt den Monatsbetrag laufend an und stoppt bei Ziel erreicht. Fortschritt `goalSaved` = schon gespart + Einzahlungen. Für die spätere Ziele-App: `F.goals` in `users/{uid}/fin/k_goals_*`. **v13:** `g.useSpar` = ganzes Sparkonto zählt (`balances().spar`), `g.withDebts` = offene Schulden anderer (`debtTot().they`) zählen mit (`goalSaved`; eigene Einzahlungen `goalSavedOwn`). Schulden pro Person `p.to` = Rückzahlung aufs Privat-/Sparkonto (`to-pick`). Betragsfeld ohne Beispiel-Platzhalter.
- **Verbindungs-Status** `ttStat()` / `F.tt.st` ('empty' = keine TestTrack-Daten im Konto, 'old' = TestTrack ohne `ttSum`), im TestTrack- und Gesundheits-Fenster. Ohne `F.ttSum` fragt CashTrack alle 20 s nach.
- **Konto & Sync:** gleicher Code wie TestTrack, aber `users/{uid}/fin/…` und `localStorage['finanz-sync']`. Im gleichen Browser (PC) verbindet CashTrack sich beim ersten Start automatisch mit dem TestTrack-Login (`F.autoTried`). **iPhone:** Home-Bildschirm-Apps haben je eigenen Speicher → in CashTrack einmal selbst anmelden. Abmelden löscht nur `finanz*`-Schlüssel (meldet Firebase aber auch für TestTrack im gleichen Browser ab).
- **Demo/Präsentation:** `?demo` oder Einstellungen → Präsentations-Modus (`localStorage['finanz-pres']`) → `KEY='finanz-demo'`, Beispieldaten `sampleState()` (6 Monate, Lehrlingslohn, Abos, Budget, TestTrack-Käufe).
- Test: `python3 tools/fin_sync_test.py` (Mock-Firebase, 3 Geräte). Für Screenshots `http://localhost:8771/finanz/index.html?demo`.
- TestTrack hat in den Einstellungen die Zeile «CashTrack (Finanzen)» (Link `finanz/`). `sw.js` von TestTrack löscht beim Update nur noch `testtrack*`-Caches.

## Testen (in der Cloud-Sandbox)
- Server starten: `cd <repo> && python3 -m http.server 8771`. App öffnen mit `http://localhost:8771/index.html?demo` (lädt Demo-Daten).
- **Playwright (Python)** mit `executable_path='/usr/bin/google-chrome'`, Kontext mit `service_workers='block'`, Viewport 390×844.
- Fremde Hosts sind gesperrt. KI- und Datenbank-Antworten mit `page.route(...)` simulieren.
- Syntax prüfen:
  `node -e "const h=require('fs').readFileSync('index.html','utf8');[...h.matchAll(/<script>([\s\S]*?)<\/script>/g)].forEach(x=>new Function(x[1]));console.log('ok')"`
- Schnelltest: `python3 tools/smoke.py` (öffnet alle Tabs und meldet JS-Fehler).
- Gründlich: `python3 tools/crawl.py 390 home` (bzw. `training`, `meals`, `cal`, `health`, `settings`; Breite 1440 = PC) tippt jeden Knopf auf der Seite und in jedem geöffneten Fenster an und meldet JS-Fehler; pro Seite parallel im Hintergrund starten (dauert Minuten). `python3 tools/func_test.py` prüft wichtige Abläufe mit Werten (Abhaken, Wasser, Essen, Training, Blutdruck, PDFs …).
- Neue Geräte zeigen zuerst die Einführung (`#intro`); in Tests vorher entfernen: `$('#intro').remove()`.

## Offen (Stand 04.12.2026, 17 Uhr)
- **Push-Cron prüfen:** Bis 16:50 lief `push.yml` nur per `workflow_dispatch`, noch nie per `schedule`. Julian hat die Cron-Zeile um 16:30 selbst auf `'1-59/5 * * * *'` geändert (Commit «Update push.yml»), damit GitHub den Zeitplan seinem Konto zuordnet. Prüfen: `gh api "repos/tom1-maxy/TestTrack/actions/workflows/push.yml/runs?per_page=5"`. Läuft weiterhin nichts per schedule: Alternative suchen (z.B. externer Cron, der `workflow_dispatch` auslöst). Manuell auslösen geht: `gh api -X POST repos/tom1-maxy/TestTrack/actions/workflows/push.yml/dispatches -f ref=main`.
- **Ziel mit CashTrack:** einfache Gesamtübersicht über die eigenen Finanzen, **alles manuell, nichts Heikles online** (keine Karten, Kontoauszüge, Bankanbindung). **Keine persönlichen Beträge in dieses Repo schreiben (öffentlich).** Vorgeschlagen, noch nicht bestätigt: 1. Lohn mit Brutto, Abzügen (AHV/IV/EO, ALV, BVG, NBU) → Netto automatisch, 13. Monatslohn. 2. Erspartes (Startbetrag) + Sparziele mit Prognose. 3. KI-Monatsrückblick «wo geht mein Geld hin». **Später eine Ziele-App** (gleiches Konto): Geld-Ziele lesen Erspartes/Sparziele aus `users/{uid}/fin` und haken sich automatisch ab.
- **CashTrack** v2 live (04.12.2026). Weitere Ideen: KI-Kassenzettel-Scan (Foto → Betrag/Kategorie, wie Mahlzeit-Foto), eigene Kategorien, Sparziele, Monats-PDF, Push «Budget fast aufgebraucht».

## Geplant / Ideen
- **Login + Online-Sync mit Firebase** (gratis), damit iPhone und PC dieselben Daten haben.
  Später enge Freunde **nur per Einladung** mit eigenem Login, nicht öffentlich.
  - **Besprochener Plan (03.12.2026), bald umsetzen:**
    - Firebase **Spark-Plan** (gratis, keine Kreditkarte). Firestore + Authentication. Fotos/Blutbild-Originale bleiben auf dem Gerät (Storage vermeiden → sonst Kosten).
    - App bleibt auf GitHub Pages; Claude ändert weiter wie bisher. **Datenstruktur vorher stabilisieren**; bei späteren Änderungen Migration für alle Nutzer mitdenken.
    - Julian erstellt das Firebase-Projekt einmal selbst (Claude führt Schritt für Schritt). Zugangsschlüssel (Service Account) als **GitHub-Secret**; Firestore-Regeln/Config als Dateien im Repo, Deploy per **GitHub Action** → Claude kann Firebase-Einstellungen per Push ändern (direkter Google-Login aus der Sandbox geht nicht).
    - **Stand Einrichtung (04.12.2026):** Projekt **«High-Test-Apps»** (ID `high-test-apps`), Spark-Plan. Authentication: nur E-Mail/Passwort. Firestore `(default)`, Regeln veröffentlicht: `match /users/{uid}/{document=**} { allow read, write: if request.auth != null && request.auth.uid == uid; }`. Autorisierte Domain `tom1-maxy.github.io` eingetragen. Web-App «TestTrack» registriert, kein Firebase Hosting. **Login + Sync in der App seit v76.** Noch offen: Einladungs-Beschränkung für Freunde, Service-Account + GitHub Action für Regeln, Standort prüfen.
    - **Web-Config (öffentlich, kein Geheimnis):**
      `apiKey:"AIzaSyD_tfqvT5zW3mX_zHocMwYqHiOCWlHX3CQ", authDomain:"high-test-apps.firebaseapp.com", projectId:"high-test-apps", storageBucket:"high-test-apps.firebasestorage.app", messagingSenderId:"870487910359", appId:"1:870487910359:web:2bfc5a5ba1198377f48d92"`
    - **Von Anfang an für mehrere Apps planen:** gleicher Login + gleiches Firebase-Projekt für eine «Kette» eigener Apps. Erste Idee: **Finanz-App**, die Ausgaben aus TestTrack (z.B. Nachfüllen/Kauf im Lager) automatisch übernimmt. Datenmodell daher app-übergreifend denken (z.B. `users/{uid}/testtrack/...`, `users/{uid}/finance/...`, gemeinsame Ereignisse wie Ausgaben).
- Echte App im App Store: braucht einen Mac und 99 USD pro Jahr. Darum bleibt es vorerst eine PWA.
- Push-Benachrichtigungen bei geschlossener App gehen ohne Server nicht. Warnungen erscheinen in der App.
