<?xml version="1.0" encoding="utf-8"?>
<!DOCTYPE TS>
<TS version="2.1">
<context>
    <name>AutocorrectBordersProcessingAlgorithm</name>
    <message>
        <location filename="../brdrq_algorithm_autocorrectborders.py" line="189"/>
        <source>brdrQ - AutoCorrectBorders</source>
        <translation type="unfinished"></translation>
    </message>
    <message>
        <location filename="../brdrq_algorithm_autocorrectborders.py" line="196"/>
        <source>brdrQ</source>
        <translation type="unfinished"></translation>
    </message>
    <message>
        <location filename="../brdrq_algorithm_autocorrectborders.py" line="214"/>
        <source>This script searches for overlap relevance between thematic borders and reference borders, and creates a resulting border based on the overlapping areas that are relevant.</source>
        <translation type="unfinished"></translation>
    </message>
    <message>
        <location filename="../brdrq_algorithm_autocorrectborders.py" line="226"/>
        <source>https://github.com/OnroerendErfgoed/brdrQ/blob/development/docs/autocorrectborders.md</source>
        <translation type="unfinished"></translation>
    </message>
    <message>
        <location filename="../brdrq_algorithm_autocorrectborders.py" line="238"/>
        <source>THEMATIC LAYER</source>
        <translation type="unfinished">Thematische laag</translation>
    </message>
    <message>
        <location filename="../brdrq_algorithm_autocorrectborders.py" line="264"/>
        <source>REFERENCE LAYER</source>
        <translation type="unfinished"></translation>
    </message>
    <message>
        <location filename="../brdrq_algorithm_autocorrectborders.py" line="344"/>
        <source>Working folder</source>
        <translation type="unfinished"></translation>
    </message>
    <message>
        <source>Outputs</source>
        <translation>Outputs</translation>
    </message>
    <message>
        <source>RESULT: the aligned layer. DIFF: what changed (DIFF_PLUS added, DIFF_MIN removed). CORRECTION: a copy of your layer with the workflow state (brdrq_state) to review and copy back.</source>
        <translation>RESULT: de uitgelijnde laag. DIFF: wat er wijzigde (DIFF_PLUS toegevoegd, DIFF_MIN verwijderd). CORRECTION: een kopie van je laag met de werkflowstatus (brdrq_state) om na te kijken en terug te kopiëren.</translation>
    </message>
    <message>
        <source>The fields of the outputs are explained in</source>
        <translation>De velden van de outputs worden uitgelegd in</translation>
    </message>
    <message>
        <source>Output layers and fields</source>
        <translation>Outputlagen en velden</translation>
    </message>
    <message>
        <source>Predictions</source>
        <translation>Voorspellingen</translation>
    </message>
    <message>
        <source>More information</source>
        <translation>Meer informatie</translation>
    </message>
    <message>
        <source>Aligns the borders of the features of a thematic layer to a reference: a reference source that is downloaded on the fly (GRB, OSM, ...) or a layer of your own project (LOCREF). Differences within the relevant distance are seen as drawing inaccuracy and are moved onto the reference; larger differences are kept.</source>
        <translation>Lijnt de grenzen van de objecten van een thematische laag uit op een referentie: een referentiebron die on-the-fly wordt gedownload (GRB, OSM, ...) of een laag van je eigen project (LOCREF). Verschillen binnen de relevante afstand worden gezien als tekenonnauwkeurigheid en naar de referentie verplaatst; grotere verschillen blijven behouden.</translation>
    </message>
    <message>
        <source>Use predictions for difficult features or when the quality matters more than the time: the result is calculated for a range of distances and only stable results are kept. Without predictions one result is calculated at the relevant distance (fast).</source>
        <translation>Gebruik voorspellingen voor moeilijke objecten of als de kwaliteit belangrijker is dan de tijd: het resultaat wordt berekend voor een reeks afstanden en enkel stabiele resultaten blijven over. Zonder voorspellingen wordt één resultaat berekend op de relevante afstand (snel).</translation>
    </message>
    <message>
        <source>Autocorrectborders (bulk)</source>
        <translation>Autocorrectborders (bulk)</translation>
    </message>
    <message>
        <source>Generic</source>
        <translation>Algemeen</translation>
    </message>
    <message>
        <source>Align the borders of a whole layer to a reference.</source>
        <translation>Lijn de grenzen van een hele laag uit op een referentie.</translation>
    </message>
    <message>
        <source>Thematic layer</source>
        <translation>Thematische laag</translation>
    </message>
    <message>
        <source>Thematic ID (unique)</source>
        <translation>Thematische ID (uniek)</translation>
    </message>
    <message>
        <source>Reference</source>
        <translation>Referentie</translation>
    </message>
    <message>
        <source>Local reference layer (only if Reference is LOCREF)</source>
        <translation>Lokale referentielaag (enkel bij LOCREF)</translation>
    </message>
    <message>
        <source>Local reference ID (unique, only if Reference is LOCREF)</source>
        <translation>Lokale referentie-ID (uniek, enkel bij LOCREF)</translation>
    </message>
    <message>
        <source>Relevant distance (m)</source>
        <translation>Relevante afstand (m)</translation>
    </message>
    <message>
        <source>Use predictions</source>
        <translation>Voorspellingen gebruiken</translation>
    </message>
    <message>
        <source>Prediction strategy</source>
        <translation>Voorspellingsstrategie</translation>
    </message>
    <message>
        <source>Full reference strategy</source>
        <translation>Strategie volledige referentie</translation>
    </message>
    <message>
        <source>Processor</source>
        <translation>Processor</translation>
    </message>
    <message>
        <source>Open domain strategy</source>
        <translation>Strategie open domein</translation>
    </message>
    <message>
        <source>Snap strategy</source>
        <translation>Snapstrategie</translation>
    </message>
    <message>
        <source>Threshold overlap (%)</source>
        <translation>Drempel overlap (%)</translation>
    </message>
    <message>
        <source>Metadata field (optional, from an earlier run)</source>
        <translation>Metadataveld (optioneel, van een eerdere run)</translation>
    </message>
    <message>
        <source>Work folder</source>
        <translation>Werkmap</translation>
    </message>
    <message>
        <source>Review percentage (%)</source>
        <translation>Reviewpercentage (%)</translation>
    </message>
    <message>
        <source>Process features in batches</source>
        <translation>Objecten in batches verwerken</translation>
    </message>
    <message>
        <source>Generate CORRECTION layer (review workflow)</source>
        <translation>CORRECTION-laag maken (review-werkwijze)</translation>
    </message>
    <message>
        <source>Load created layers in QGIS project</source>
        <translation>Gemaakte lagen in het QGIS-project laden</translation>
    </message>
    <message>
        <source>Add metadata to output</source>
        <translation>Metadata aan output toevoegen</translation>
    </message>
    <message>
        <source>Add attributes to output</source>
        <translation>Attributen aan output toevoegen</translation>
    </message>
    <message>
        <source>Show intermediate results (if the processor provides them)</source>
        <translation>Tussenresultaten tonen (als de processor ze levert)</translation>
    </message>
    <message>
        <source>Write extra brdr log</source>
        <translation>Extra brdr-log schrijven</translation>
    </message>
    <message>
        <source>Generate NOT_CHANGED layer</source>
        <translation>NOT_CHANGED-laag maken</translation>
    </message>
</context>
<context>
    <name>BrdrQPlugin</name>
    <message>
        <location filename="../brdrq_plugin.py" line="174"/>
        <source>brdrQ - version</source>
        <translation>brdrQ - versie</translation>
    </message>
    <message>
        <location filename="../brdrq_plugin.py" line="1"/>
        <source>Settings...</source>
        <translation>Instellingen...</translation>
    </message>
    <message>
        <source>Generic</source>
        <translation>Algemeen</translation>
    </message>
    <message>
        <source>Flanders (GRB)</source>
        <translation>Vlaanderen (GRB)</translation>
    </message>
    <message>
        <source>FeatureAligner</source>
        <translation>FeatureAligner</translation>
    </message>
    <message>
        <source>FeatureAligner: align one feature at a time and compare predictions</source>
        <translation>FeatureAligner: lijn één object per keer uit en vergelijk voorspellingen</translation>
    </message>
    <message>
        <source>Autocorrectborders (bulk)</source>
        <translation>Autocorrectborders (bulk)</translation>
    </message>
    <message>
        <source>Autocorrectborders: align the borders of a whole layer to a reference</source>
        <translation>Autocorrectborders: lijn de grenzen van een hele laag uit op een referentie</translation>
    </message>
    <message>
        <source>Copy geometries</source>
        <translation>Geometrieën kopiëren</translation>
    </message>
    <message>
        <source>Copy accepted geometries from a CORRECTION layer to the original layer</source>
        <translation>Kopieer aanvaarde geometrieën van een CORRECTION-laag naar de originele laag</translation>
    </message>
    <message>
        <source>GRB Updater (Flanders)</source>
        <translation>GRB Updater (Vlaanderen)</translation>
    </message>
    <message>
        <source>GRB Updater: update a layer to the current GRB and list what changed</source>
        <translation>GRB Updater: werk een laag bij naar het huidige GRB en toon wat er wijzigde</translation>
    </message>
    <message>
        <source>Settings: general options, reference sources and the Flanders (GRB) tools</source>
        <translation>Instellingen: algemene opties, referentiebronnen en de Vlaamse (GRB) tools</translation>
    </message>
</context>
<context>
    <name>BrdrQReferenceSourcesTab</name>
    <message>
        <location filename="../brdrq_reference_sources_tab.py" line="1"/>
        <source>Local layer</source>
        <translation>Lokale laag</translation>
    </message>
    <message>
        <location filename="../brdrq_reference_sources_tab.py" line="1"/>
        <source>GRB Flanders (types)</source>
        <translation>GRB Vlaanderen (types)</translation>
    </message>
    <message>
        <location filename="../brdrq_reference_sources_tab.py" line="1"/>
        <source>ADPF (administrative fiscal parcels)</source>
        <translation>ADPF (administratieve fiscale percelen)</translation>
    </message>
    <message>
        <location filename="../brdrq_reference_sources_tab.py" line="1"/>
        <source>OpenStreetMap (OSM)</source>
        <translation>OpenStreetMap (OSM)</translation>
    </message>
    <message>
        <location filename="../brdrq_reference_sources_tab.py" line="1"/>
        <source>Belgian cadastral parcels</source>
        <translation>Belgische kadastrale percelen</translation>
    </message>
    <message>
        <location filename="../brdrq_reference_sources_tab.py" line="1"/>
        <source>Dutch cadastre (BRK)</source>
        <translation>Nederlands kadaster (BRK)</translation>
    </message>
    <message>
        <location filename="../brdrq_reference_sources_tab.py" line="1"/>
        <source>My WFS layers (FeatureAligner only)</source>
        <translation>Mijn WFS-lagen (alleen FeatureAligner)</translation>
    </message>
    <message>
        <location filename="../brdrq_reference_sources_tab.py" line="1"/>
        <source>Choose which reference sources are offered in the reference list of the FeatureAligner and Autocorrectborders. A source that is switched off is only hidden from these lists: models and scripts that use it keep working.</source>
        <translation>Kies welke referentiebronnen worden aangeboden in de referentielijst van de FeatureAligner en Autocorrectborders. Een bron die is uitgeschakeld, wordt alleen uit deze lijsten verborgen: modellen en scripts die ze gebruiken blijven werken.</translation>
    </message>
    <message>
        <location filename="../brdrq_reference_sources_tab.py" line="1"/>
        <source>Local layer (always available)</source>
        <translation>Lokale laag (altijd beschikbaar)</translation>
    </message>
    <message>
        <location filename="../brdrq_reference_sources_tab.py" line="1"/>
        <source>none</source>
        <translation>geen</translation>
    </message>
    <message>
        <location filename="../brdrq_reference_sources_tab.py" line="1"/>
        <source>Save a WFS layer as reference (FeatureAligner only)</source>
        <translation>Een WFS-laag als referentie bewaren (alleen FeatureAligner)</translation>
    </message>
    <message>
        <location filename="../brdrq_reference_sources_tab.py" line="1"/>
        <source>Name of the reference option</source>
        <translation>Naam van de referentie-optie</translation>
    </message>
    <message>
        <location filename="../brdrq_reference_sources_tab.py" line="1"/>
        <source>Save as reference</source>
        <translation>Bewaar als referentie</translation>
    </message>
    <message>
        <location filename="../brdrq_reference_sources_tab.py" line="1"/>
        <source>Remove selected WFS reference</source>
        <translation>Geselecteerde WFS-referentie verwijderen</translation>
    </message>
    <message>
        <location filename="../brdrq_reference_sources_tab.py" line="1"/>
        <source>WFS layer</source>
        <translation>WFS-laag</translation>
    </message>
    <message>
        <location filename="../brdrq_reference_sources_tab.py" line="1"/>
        <source>WFS unique ID</source>
        <translation>WFS unieke ID</translation>
    </message>
    <message>
        <location filename="../brdrq_reference_sources_tab.py" line="1"/>
        <source>WFS reference name</source>
        <translation>Naam WFS-referentie</translation>
    </message>
    <message>
        <location filename="../brdrq_reference_sources_tab.py" line="1"/>
        <source>Choose a WFS layer of the project first.</source>
        <translation>Kies eerst een WFS-laag van het project.</translation>
    </message>
    <message>
        <location filename="../brdrq_reference_sources_tab.py" line="1"/>
        <source>Saved '{label}'. Press OK to use it.</source>
        <translation>'{label}' is bewaard. Klik op OK om ze te gebruiken.</translation>
    </message>
    <message>
        <location filename="../brdrq_reference_sources_tab.py" line="1"/>
        <source>Removed '{name}'.</source>
        <translation>'{name}' is verwijderd.</translation>
    </message>
    <message>
        <location filename="../brdrq_reference_sources_tab.py" line="1"/>
        <source>'{name}' was not found.</source>
        <translation>'{name}' werd niet gevonden.</translation>
    </message>
    <message>
        <location filename="../brdrq_reference_sources_tab.py" line="1"/>
        <source>No sources available.</source>
        <translation>Geen bronnen beschikbaar.</translation>
    </message>
</context>
<context>
    <name>BrdrQReferenceWidget</name>
    <message>
        <location filename="../brdrq_reference_widget.py" line="1"/>
        <source>This reference source is switched off in brdrQ &gt; Settings &gt; Reference sources. It still works for this choice; switch it on again or choose another source.</source>
        <translation>Deze referentiebron is uitgeschakeld in brdrQ &gt; Instellingen &gt; Referentiebronnen. Ze werkt nog voor deze keuze; schakel ze opnieuw in of kies een andere bron.</translation>
    </message>
</context>
<context>
    <name>BrdrQSettingsDialog</name>
    <message>
        <source>Ask for confirmation before saving a geometry in the FeatureAligner</source>
        <translation>Om bevestiging vragen voor een geometrie wordt bewaard in de FeatureAligner</translation>
    </message>
    <message>
        <source>Saving writes to your layer and cannot be undone with Ctrl+Z. Switch it off to save without asking.</source>
        <translation>Bewaren schrijft naar je laag en kan niet met Ctrl+Z ongedaan worden gemaakt. Zet het uit om zonder te vragen te bewaren.</translation>
    </message>
    <message>
        <location filename="../brdrq_settings_dialog.py" line="1"/>
        <source>Reference sources</source>
        <translation>Referentiebronnen</translation>
    </message>
    <message>
        <location filename="../brdrq_settings_dialog.py" line="1"/>
        <source>brdrQ Settings</source>
        <translation>brdrQ-instellingen</translation>
    </message>
    <message>
        <location filename="../brdrq_settings_dialog.py" line="1"/>
        <source>Simple</source>
        <translation>Eenvoudig</translation>
    </message>
    <message>
        <location filename="../brdrq_settings_dialog.py" line="1"/>
        <source>Advanced</source>
        <translation>Geavanceerd</translation>
    </message>
    <message>
        <location filename="../brdrq_settings_dialog.py" line="1"/>
        <source>Simple shows the most used options, Advanced shows all of them.</source>
        <translation>Eenvoudig toont de meest gebruikte opties, Geavanceerd toont ze allemaal.</translation>
    </message>
    <message>
        <location filename="../brdrq_settings_dialog.py" line="1"/>
        <source>UI level</source>
        <translation>Gebruikersniveau</translation>
    </message>
    <message>
        <location filename="../brdrq_settings_dialog.py" line="1"/>
        <source>Show Flanders (GRB) tools</source>
        <translation>Vlaamse (GRB) tools tonen</translation>
    </message>
    <message>
        <location filename="../brdrq_settings_dialog.py" line="1"/>
        <source>Shows the GRB Updater in the brdrQ menu, the toolbar and the Processing Toolbox. Switch it off outside Flanders.</source>
        <translation>Toont de GRB Updater in het brdrQ-menu, de werkbalk en de Processing Toolbox. Schakel dit uit buiten Vlaanderen.</translation>
    </message>
    <message>
        <location filename="../brdrq_settings_dialog.py" line="1"/>
        <source>The GRB Updater is the only Flanders-specific tool. If the Processing Toolbox does not update, restart QGIS.</source>
        <translation>De GRB Updater is de enige Vlaanderen-specifieke tool. Wordt de Processing Toolbox niet bijgewerkt, herstart dan QGIS.</translation>
    </message>
    <message>
        <location filename="../brdrq_settings_dialog.py" line="1"/>
        <source>General</source>
        <translation>Algemeen</translation>
    </message>
</context>
<context>
    <name>brdrQSettings</name>
    <message>
        <location filename="../brdrq_settings.py" line="1"/>
        <source>Reference sources...</source>
        <translation>Referentiebronnen...</translation>
    </message>
    <message>
        <location filename="../brdrq_settings.py" line="1"/>
        <source>This reference source is switched off in brdrQ &gt; Settings &gt; Reference sources. It still works for this choice; switch it on again or choose another source.</source>
        <translation>Deze referentiebron is uitgeschakeld in brdrQ &gt; Instellingen &gt; Referentiebronnen. Ze werkt nog voor deze keuze; schakel ze opnieuw in of kies een andere bron.</translation>
    </message>
    <message>
        <location filename="../brdrq_settings.py" line="1"/>
        <source>Showing basic settings. Change in brdrQ Settings.</source>
        <translation>Basisinstellingen worden getoond. Wijzig dit in de brdrQ-instellingen.</translation>
    </message>
</context>
<context>
    <name>brdrQDockWidgetBase</name>
    <message>
        <source>Save geometry</source>
        <translation>Geometrie bewaren</translation>
    </message>
    <message>
        <source>Restore original</source>
        <translation>Origineel terugzetten</translation>
    </message>
    <message>
        <location filename="../brdrq_dockwidget_featurealigner.ui" line="17"/>
        <source>brdrQ</source>
        <translation type="unfinished"></translation>
    </message>
    <message>
        <location filename="../brdrq_dockwidget_featurealigner.ui" line="128"/>
        <source>&lt;!DOCTYPE HTML PUBLIC &quot;-//W3C//DTD HTML 4.0//EN&quot; &quot;http://www.w3.org/TR/REC-html40/strict.dtd&quot;&gt;
&lt;html&gt;&lt;head&gt;&lt;meta name=&quot;qrichtext&quot; content=&quot;1&quot; /&gt;&lt;style type=&quot;text/css&quot;&gt;
p, li { white-space: pre-wrap; }
&lt;/style&gt;&lt;/head&gt;&lt;body style=&quot; font-family:&apos;MS Shell Dlg 2&apos;; font-size:7.8pt; font-weight:400; font-style:normal;&quot;&gt;
&lt;p style=&quot; margin-top:0px; margin-bottom:0px; margin-left:0px; margin-right:0px; -qt-block-indent:0; text-indent:0px;&quot;&gt;                                &lt;/p&gt;
&lt;p style=&quot; margin-top:0px; margin-bottom:0px; margin-left:0px; margin-right:0px; -qt-block-indent:0; text-indent:0px;&quot;&gt;                                 &lt;/p&gt;
&lt;p style=&quot; margin-top:0px; margin-bottom:0px; margin-left:0px; margin-right:0px; -qt-block-indent:0; text-indent:0px;&quot;&gt;                                 &lt;/p&gt;
&lt;p style=&quot; margin-top:0px; margin-bottom:0px; margin-left:0px; margin-right:0px; -qt-block-indent:0; text-indent:0px;&quot;&gt;LOG                             &lt;/p&gt;&lt;/body&gt;&lt;/html&gt;</source>
        <translation type="unfinished"></translation>
    </message>
    <message>
        <location filename="../brdrq_dockwidget_featurealigner.ui" line="49"/>
        <source>GRAFIEK</source>
        <translation type="unfinished"></translation>
    </message>
    <message>
        <location filename="../brdrq_dockwidget_featurealigner.ui" line="56"/>
        <source>VISUALISEER predictions</source>
        <translation>visualiseer voorspellingen</translation>
    </message>
    <message>
        <location filename="../brdrq_dockwidget_featurealigner.ui" line="112"/>
        <source>SETTINGS</source>
        <translation type="unfinished"></translation>
    </message>
    <message>
        <location filename="../brdrq_dockwidget_featurealigner.ui" line="119"/>
        <source>HELP</source>
        <translation type="unfinished"></translation>
    </message>
    <message>
        <location filename="../brdrq_dockwidget_featurealigner.ui" line="86"/>
        <source>alleen geselecteerde features</source>
        <translation type="unfinished"></translation>
    </message>
    <message>
        <location filename="../brdrq_dockwidget_featurealigner.ui" line="24"/>
        <source> RESET GEOM - (!)enkel binnen sessie (!)</source>
        <translation type="unfinished"></translation>
    </message>
    <message>
        <location filename="../brdrq_dockwidget_featurealigner.ui" line="71"/>
        <source>Feature-selectie-opties</source>
        <translation type="unfinished"></translation>
    </message>
    <message>
        <location filename="../brdrq_dockwidget_featurealigner.ui" line="99"/>
        <source>Selecteer feature(s) op kaart</source>
        <translation type="unfinished"></translation>
    </message>
    <message>
        <location filename="../brdrq_dockwidget_featurealigner.ui" line="142"/>
        <source>Lijst van (alle, geselecteerde of aangeklikte) features:</source>
        <translation type="unfinished"></translation>
    </message>
    <message>
        <location filename="../brdrq_dockwidget_featurealigner.ui" line="158"/>
        <source> SAVE GEOM - (!) Wijzigt uw dataset(!)</source>
        <translation type="unfinished"></translation>
    </message>
    <message>
        <source>1. Layer</source>
        <translation>1. Laag</translation>
    </message>
    <message>
        <source>2. Feature(s)</source>
        <translation>2. Object(en)</translation>
    </message>
    <message>
        <source>3. Reference &amp; distance</source>
        <translation>3. Referentie &amp; afstand</translation>
    </message>
    <message>
        <source>4. Predictions</source>
        <translation>4. Predictions</translation>
    </message>
    <message>
        <source>5. Save</source>
        <translation>5. Opslaan</translation>
    </message>
    <message>
        <source>Relevant distance (m):</source>
        <translation>Relevante afstand (m):</translation>
    </message>
    <message>
        <source>Change...</source>
        <translation>Wijzigen...</translation>
    </message>
    <message>
        <source>Max. relevant distance: -</source>
        <translation>Max. relevante afstand: -</translation>
    </message>
    <message>
        <source>More tools</source>
        <translation>Meer tools</translation>
    </message>
    <message>
        <source>Log</source>
        <translation>Log</translation>
    </message>
    <message>
        <source>Plot, Visualize, WKT and partial area</source>
        <translation>Plot, Visualize, WKT en deelgebied</translation>
    </message>
    <message>
        <source>Technical messages of the last calculation</source>
        <translation>Technische meldingen van de laatste berekening</translation>
    </message>
</context>
<context>
    <name>brdrQDockWidget</name>
    <message>
        <source>Save geometry</source>
        <translation>Geometrie bewaren</translation>
    </message>
    <message>
        <source>Restore original</source>
        <translation>Origineel terugzetten</translation>
    </message>
    <message>
        <source>Save</source>
        <translation>Bewaren</translation>
    </message>
    <message>
        <source>Restore</source>
        <translation>Terugzetten</translation>
    </message>
    <message>
        <source>Save the geometry to layer '%s'? This changes your layer and cannot be undone with Ctrl+Z.</source>
        <translation>De geometrie bewaren in laag '%s'? Dit wijzigt je laag en kan niet met Ctrl+Z ongedaan worden gemaakt.</translation>
    </message>
    <message>
        <source>Do not ask again</source>
        <translation>Niet meer vragen</translation>
    </message>
    <message>
        <source>Geometry saved to layer '%s'</source>
        <translation>Geometrie bewaard in laag '%s'</translation>
    </message>
    <message>
        <source>Original geometry restored</source>
        <translation>Originele geometrie teruggezet</translation>
    </message>
    <message>
        <source>Change...</source>
        <translation>Wijzigen...</translation>
    </message>
    <message>
        <source>Change</source>
        <translation>Wijzigen</translation>
    </message>
    <message>
        <source>Reference:</source>
        <translation>Referentie:</translation>
    </message>
    <message>
        <source>(switched off in brdrQ Settings &gt; Reference sources)</source>
        <translation>(uitgeschakeld in brdrQ Settings &gt; Reference sources)</translation>
    </message>
    <message>
        <source>Max. relevant distance:</source>
        <translation>Max. relevante afstand:</translation>
    </message>
    <message>
        <source>More tools</source>
        <translation>Meer tools</translation>
    </message>
    <message>
        <source>partial area active</source>
        <translation>deelgebied actief</translation>
    </message>
    <message>
        <source>Technical messages appear here</source>
        <translation>Technische meldingen verschijnen hier</translation>
    </message>
</context>
<context>
    <name>BrdrqHelp</name>
    <message>
        <source>The layer with the features you want to align. Every feature needs a unique ID.</source>
        <translation>De laag met de objecten die je wilt uitlijnen. Elk object heeft een unieke ID nodig.</translation>
    </message>
    <message>
        <source>Field with a unique value for every feature of the thematic layer. The results are linked to the original features with this ID.</source>
        <translation>Veld met een unieke waarde voor elk object van de thematische laag. De resultaten worden met deze ID aan de originele objecten gekoppeld.</translation>
    </message>
    <message>
        <source>The data to align to: a downloaded reference source (GRB, OSM, ...) or a layer of your own project (LOCREF).</source>
        <translation>De data waarop wordt uitgelijnd: een gedownloade referentiebron (GRB, OSM, ...) of een laag van je eigen project (LOCREF).</translation>
    </message>
    <message>
        <source>Tick the reference sources that should be offered in the reference list of the FeatureAligner and Autocorrectborders. A source that is switched off is only hidden: models and scripts that use it keep working.</source>
        <translation>Vink de referentiebronnen aan die in de referentielijst van de FeatureAligner en Autocorrectborders moeten worden aangeboden. Een bron die is uitgeschakeld, wordt alleen verborgen: modellen en scripts die ze gebruiken blijven werken.</translation>
    </message>
    <message>
        <source>Open the brdrQ Settings (tab Reference sources) to choose which sources are offered and to save WFS layers as references.</source>
        <translation>Open de brdrQ-instellingen (tabblad Referentiebronnen) om te kiezen welke bronnen worden aangeboden en om WFS-lagen als referentie te bewaren.</translation>
    </message>
    <message>
        <source>Only used with LOCREF: the layer in your project to align to.</source>
        <translation>Alleen gebruikt bij LOCREF: de laag in je project waarop wordt uitgelijnd.</translation>
    </message>
    <message>
        <source>Only used with LOCREF: field with a unique value for every feature of the reference layer.</source>
        <translation>Alleen gebruikt bij LOCREF: veld met een unieke waarde voor elk object van de referentielaag.</translation>
    </message>
    <message>
        <source>The largest distance (in meters) over which a border may be moved. Differences within this distance are seen as drawing inaccuracy and are moved onto the reference; larger differences are kept.</source>
        <translation>De grootste afstand (in meter) waarover een grens verschoven mag worden. Verschillen binnen deze afstand worden gezien als tekenonnauwkeurigheid en naar de referentie verplaatst; grotere verschillen blijven behouden.</translation>
    </message>
    <message>
        <source>The largest relevant distance (in meters) that is calculated and that you can choose with the slider. A larger distance can repair larger inaccuracies, but can also pull a border to the wrong reference border.</source>
        <translation>De grootste relevante afstand (in meter) die wordt berekend en die je met de schuifbalk kunt kiezen. Een grotere afstand kan grotere onnauwkeurigheden herstellen, maar kan een grens ook naar de verkeerde referentiegrens trekken.</translation>
    </message>
    <message>
        <source>Calculate the result for a range of relevant distances (0 up to the relevant distance) and keep the stable results. Gives better results for difficult features, but takes longer.</source>
        <translation>Bereken het resultaat voor een reeks relevante afstanden (van 0 tot de relevante afstand) en bewaar de stabiele resultaten. Geeft betere resultaten voor moeilijke objecten, maar duurt langer.</translation>
    </message>
    <message>
        <source>Which predictions end up in the output: all of them, only the best one, or the original geometry when there is doubt. Only used with predictions.</source>
        <translation>Welke voorspellingen in de output terechtkomen: alle, enkel de beste, of de originele geometrie bij twijfel. Enkel gebruikt met voorspellingen.</translation>
    </message>
    <message>
        <source>How much preference is given to predictions that consist of whole reference polygons (a clean result): only those, prefer them, or no preference.</source>
        <translation>Hoeveel voorkeur krijgen voorspellingen die uit hele referentiepolygonen bestaan (een nette uitkomst): enkel die, die voorkeur geven, of geen voorkeur.</translation>
    </message>
    <message>
        <source>What happens with the parts of a feature that are not covered by any reference polygon (for example a street or a river): remove them, keep them as they are, or snap their borders to the reference.</source>
        <translation>Wat er gebeurt met de delen van een object die door geen enkele referentiepolygoon bedekt zijn (bijvoorbeeld een straat of een rivier): verwijderen, ongewijzigd laten, of de grenzen op de referentie snappen.</translation>
    </message>
    <message>
        <source>The calculation method. Leave it on the default (AlignerGeometryProcessor) unless you have a specific reason to choose another one.</source>
        <translation>De rekenmethode. Laat dit op de standaardwaarde (AlignerGeometryProcessor) staan, tenzij je een specifieke reden hebt om een andere te kiezen.</translation>
    </message>
    <message>
        <source>Used by the snap processor: whether a border may snap anywhere on a reference border or should prefer the reference vertices.</source>
        <translation>Gebruikt door de snap-processor: of een grens overal op een referentiegrens mag snappen of liever op de referentievertices.</translation>
    </message>
    <message>
        <source>Fallback rule (in %): when it cannot be decided from the distances whether a reference polygon belongs to your feature, it is included when at least this percentage of it is covered by your feature.</source>
        <translation>Terugvalregel (in %): als aan de hand van de afstanden niet kan worden bepaald of een referentiepolygoon bij je object hoort, wordt die toegevoegd wanneer minstens dit percentage ervan door je object wordt bedekt.</translation>
    </message>
    <message>
        <source>Results that changed more than this percentage of the original area get the state to_review in the CORRECTION layer, so you can check them.</source>
        <translation>Resultaten die meer dan dit percentage van de oorspronkelijke oppervlakte wijzigden, krijgen de status to_review in de CORRECTION-laag, zodat je ze kunt nakijken.</translation>
    </message>
    <message>
        <source>Folder where the output GeoPackages are written. Leave empty to use the default folder.</source>
        <translation>Map waarin de GeoPackages van de output worden weggeschreven. Laat leeg om de standaardmap te gebruiken.</translation>
    </message>
    <message>
        <source>RESULT is the aligned layer, DIFF shows what changed (DIFF_PLUS added, DIFF_MIN removed), CORRECTION is a copy of your layer with the workflow state (brdrq_state) to review and copy back.</source>
        <translation>RESULT is de uitgelijnde laag, DIFF toont wat er wijzigde (DIFF_PLUS toegevoegd, DIFF_MIN verwijderd), CORRECTION is een kopie van je laag met de werkflowstatus (brdrq_state) om na te kijken en terug te kopiëren.</translation>
    </message>
    <message>
        <source>A copy of the thematic layer with the field brdrq_state for review workflows. Disable it when you only need RESULT and DIFF.</source>
        <translation>Een kopie van de thematische laag met het veld brdrq_state voor review-werkflows. Zet dit uit als je enkel RESULT en DIFF nodig hebt.</translation>
    </message>
    <message>
        <source>Add the created layers to the project. Disable it when the tool is a step in a model; the outputs are still returned to the model. The files are still written to the work folder.</source>
        <translation>Voeg de aangemaakte lagen toe aan het project. Zet dit uit als de tool een stap in een model is; de outputs worden nog steeds aan het model teruggegeven. De bestanden worden nog steeds naar de werkmap geschreven.</translation>
    </message>
    <message>
        <source>An extra layer with the features that did not change (brdrq_state = not_changed), with their original attributes and geometry.</source>
        <translation>Een extra laag met de objecten die niet wijzigden (brdrq_state = not_changed), met hun originele attributen en geometrie.</translation>
    </message>
    <message>
        <source>Add the field brdr_metadata (the settings and the result of the alignment as JSON) to the output, so the alignment can be traced and compared later.</source>
        <translation>Voeg het veld brdr_metadata (de instellingen en het resultaat van de uitlijning als JSON) toe aan de output, zodat de uitlijning later kan worden getraceerd en vergeleken.</translation>
    </message>
    <message>
        <source>Field of the thematic layer that holds brdr_metadata of an earlier alignment (brdr_observations: only the changes since that date are checked).</source>
        <translation>Veld van de thematische laag met de brdr_metadata van een eerdere uitlijning (brdr_observations: enkel de wijzigingen sinds die datum worden gecontroleerd).</translation>
    </message>
    <message>
        <source>Add the brdr_* fields (area, change, stability, evaluation, ...) to the output.</source>
        <translation>Voeg de brdr_*-velden (oppervlakte, wijziging, stabiliteit, evaluatie, ...) toe aan de output.</translation>
    </message>
    <message>
        <source>Process the features in batches, with progress between batches and a possible cancel. Disable it to process everything in one call.</source>
        <translation>Verwerk de objecten in batches, met voortgang tussen de batches en de mogelijkheid om te annuleren. Zet dit uit om alles in één keer te verwerken.</translation>
    </message>
    <message>
        <source>Show intermediate processing results, when the chosen processor provides them. Useful to understand a result, slower for large layers.</source>
        <translation>Toon tussenresultaten van de verwerking, als de gekozen processor die levert. Nuttig om een resultaat te begrijpen, trager voor grote lagen.</translation>
    </message>
    <message>
        <source>Write the extra log messages of brdr to the log.</source>
        <translation>Schrijf de extra logberichten van brdr naar de log.</translation>
    </message>
    <message>
        <source>brdrq_state is the workflow status of a feature in the CORRECTION layer (for example auto_updated, to_review, not_changed, manual_updated).</source>
        <translation>brdrq_state is de werkflowstatus van een object in de CORRECTION-laag (bijvoorbeeld auto_updated, to_review, not_changed, manual_updated).</translation>
    </message>
    <message>
        <source>The layer whose geometries are replaced. The changes are made in its edit buffer: review and save, or undo with Ctrl+Z.</source>
        <translation>De laag waarvan de geometrieën worden vervangen. De wijzigingen gebeuren in de edit buffer: nakijken en opslaan, of ongedaan maken met Ctrl+Z.</translation>
    </message>
    <message>
        <source>The CORRECTION layer made by a brdrQ tool, with the aligned geometries and the field brdrq_state.</source>
        <translation>De CORRECTION-laag die door een brdrQ-tool werd gemaakt, met de uitgelijnde geometrieën en het veld brdrq_state.</translation>
    </message>
    <message>
        <source>Only features with one of these brdrq_state values are copied. All other features of the original layer stay unchanged.</source>
        <translation>Enkel objecten met een van deze brdrq_state-waarden worden gekopieerd. Alle andere objecten van de originele laag blijven ongewijzigd.</translation>
    </message>
    <message>
        <source>A WFS layer of the project that you want to use as a reference. Add one via Layer &gt; Add Layer &gt; Add WFS Layer.</source>
        <translation>Een WFS-laag van het project die je als referentie wilt gebruiken. Voeg er een toe via Laag &gt; Laag toevoegen &gt; WFS-laag toevoegen.</translation>
    </message>
    <message>
        <source>Field with a unique value for every feature of the WFS layer.</source>
        <translation>Veld met een unieke waarde voor elk object van de WFS-laag.</translation>
    </message>
    <message>
        <source>Name under which the WFS layer appears in the list of reference sources.</source>
        <translation>Naam waaronder de WFS-laag in de lijst met referentiebronnen verschijnt.</translation>
    </message>
    <message>
        <source>Save the chosen WFS layer as a reference source, so you can choose it in the list of references.</source>
        <translation>Bewaar de gekozen WFS-laag als referentiebron, zodat je ze in de lijst met referenties kunt kiezen.</translation>
    </message>
    <message>
        <source>Remove the saved WFS reference that is selected in the list above.</source>
        <translation>Verwijder de bewaarde WFS-referentie die in de lijst hierboven is geselecteerd.</translation>
    </message>
    <message>
        <source>Use these settings for the FeatureAligner.</source>
        <translation>Gebruik deze instellingen voor de FeatureAligner.</translation>
    </message>
    <message>
        <source>Close the window without changing the settings.</source>
        <translation>Sluit het venster zonder de instellingen te wijzigen.</translation>
    </message>
    <message>
        <source>The thematic layer with the features to align.</source>
        <translation>De thematische laag met de objecten om uit te lijnen.</translation>
    </message>
    <message>
        <source>List of the features of the layer. Choose one to calculate its predictions.</source>
        <translation>Lijst met de objecten van de laag. Kies er een om de voorspellingen te berekenen.</translation>
    </message>
    <message>
        <source>Predictions for the selected feature: results that stay the same over a range of relevant distances. Choose one to preview it on the map.</source>
        <translation>Voorspellingen voor het gekozen object: resultaten die gelijk blijven over een reeks relevante afstanden. Kies er een om ze op de kaart te bekijken.</translation>
    </message>
    <message>
        <source>Relevant distance (in meters) used for the preview of the selected feature. Move it to see how the result changes.</source>
        <translation>Relevante afstand (in meter) die voor de voorvertoning van het gekozen object wordt gebruikt. Verschuif om te zien hoe het resultaat verandert.</translation>
    </message>
    <message>
        <source>Choose the reference source and the alignment settings (relevant distance, strategies, processor).</source>
        <translation>Kies de referentiebron en de uitlijningsinstellingen (relevante afstand, strategieën, processor).</translation>
    </message>
    <message>
        <source>Write the previewed geometry to this feature. This changes your layer: the change is saved directly to the data source and cannot be undone with Ctrl+Z. Use Restore original to go back.</source>
        <translation>Schrijf de getoonde geometrie naar dit object. Dit wijzigt je laag: de wijziging wordt rechtstreeks in de gegevensbron bewaard en kan niet met Ctrl+Z ongedaan worden gemaakt. Gebruik Originele terugzetten om terug te gaan.</translation>
    </message>
    <message>
        <source>Put back the original geometry of this feature and set its state to to_update. Works for features of this layer; the original is kept in the field brdrq_original_wkt.</source>
        <translation>Zet de originele geometrie van dit object terug en zet de status op to_update. Werkt voor objecten van deze laag; de originele geometrie wordt bewaard in het veld brdrq_original_wkt.</translation>
    </message>
    <message>
        <source>Show only the features with a given workflow state (brdrq_state) of a CORRECTION layer, for example the ones to review.</source>
        <translation>Toon enkel de objecten met een bepaalde werkflowstatus (brdrq_state) van een CORRECTION-laag, bijvoorbeeld die om na te kijken.</translation>
    </message>
    <message>
        <source>More in the documentation</source>
        <translation>Meer in de documentatie</translation>
    </message>
    <message>
        <source>Relevant distance</source>
        <translation>Relevante afstand</translation>
    </message>
    <message>
        <source>Reference sources</source>
        <translation>Referentiebronnen</translation>
    </message>
    <message>
        <source>Open domain</source>
        <translation>Open domein</translation>
    </message>
    <message>
        <source>Processor</source>
        <translation>Processor</translation>
    </message>
    <message>
        <source>Predictions and evaluation</source>
        <translation>Voorspellingen en evaluatie</translation>
    </message>
    <message>
        <source>Output layers and fields</source>
        <translation>Outputlagen en velden</translation>
    </message>
    <message>
        <source>Results and workflow status</source>
        <translation>Resultaten en werkflowstatus</translation>
    </message>
    <message>
        <source>Metadata (brdr_metadata)</source>
        <translation>Metadata (brdr_metadata)</translation>
    </message>
    <message>
        <source>The reference source the features are aligned to. Click to change it in the settings; the maximal relevant distance limits how far borders may move.</source>
        <translation>De referentiebron waarop de objecten worden uitgelijnd. Klik om ze te wijzigen in de instellingen; de maximale relevante afstand beperkt hoe ver grenzen mogen verschuiven.</translation>
    </message>
</context>
<context>
    <name>AutoUpdateBordersProcessingAlgorithm</name>
    <message>
        <source>Outputs</source>
        <translation>Outputs</translation>
    </message>
    <message>
        <source>RESULT: the aligned layer. DIFF: what changed (DIFF_PLUS added, DIFF_MIN removed). CORRECTION: a copy of your layer with the workflow state (brdrq_state) to review and copy back.</source>
        <translation>RESULT: de uitgelijnde laag. DIFF: wat er wijzigde (DIFF_PLUS toegevoegd, DIFF_MIN verwijderd). CORRECTION: een kopie van je laag met de werkflowstatus (brdrq_state) om na te kijken en terug te kopiëren.</translation>
    </message>
    <message>
        <source>The fields of the outputs are explained in</source>
        <translation>De velden van de outputs worden uitgelegd in</translation>
    </message>
    <message>
        <source>Output layers and fields</source>
        <translation>Outputlagen en velden</translation>
    </message>
    <message>
        <source>Predictions</source>
        <translation>Voorspellingen</translation>
    </message>
    <message>
        <source>More information</source>
        <translation>Meer informatie</translation>
    </message>
    <message>
        <source>Updates geometries that were aligned to an older version of the GRB (Flanders) to the current GRB. Only the features that are affected by GRB changes since the earlier alignment are realigned, based on predictions and on the brdr_metadata of that earlier alignment.</source>
        <translation>Werkt geometrieën bij die op een oudere versie van het GRB (Vlaanderen) werden uitgelijnd naar het actuele GRB. Enkel de objecten die door GRB-wijzigingen sinds de vorige uitlijning geraakt zijn, worden opnieuw uitgelijnd, op basis van voorspellingen en van de brdr_metadata van die vorige uitlijning.</translation>
    </message>
    <message>
        <source>This tool always works with predictions: the result is calculated for a range of distances up to the relevant distance and only stable results are kept. Choose the field with brdr_metadata of the earlier alignment as metadata field to only check the changes since that date.</source>
        <translation>Deze tool werkt altijd met voorspellingen: het resultaat wordt berekend voor een reeks afstanden tot de relevante afstand en enkel stabiele resultaten blijven over. Kies het veld met de brdr_metadata van de vorige uitlijning als metadataveld om enkel de wijzigingen sinds die datum te controleren.</translation>
    </message>
</context>
<context>
    <name>Processing</name>
    <message>
        <source>Copies the geometries of a brdrQ CORRECTION layer to the original thematic layer. Features are matched on the thematic ID; only features with a selected brdrq_state (default: auto_updated and manual_updated) are copied, all others stay unchanged.</source>
        <translation>Kopieert de geometrieën van een brdrQ CORRECTION-laag naar de originele thematische laag. Objecten worden op de thematische ID gekoppeld; enkel objecten met een gekozen brdrq_state (standaard: auto_updated en manual_updated) worden gekopieerd, alle andere blijven ongewijzigd.</translation>
    </message>
    <message>
        <source>Output</source>
        <translation>Output</translation>
    </message>
    <message>
        <source>No new layer: the changes are made in the edit buffer of the original layer. Review them and save, or undo (Ctrl+Z).</source>
        <translation>Geen nieuwe laag: de wijzigingen gebeuren in de edit buffer van de originele laag. Kijk ze na en sla op, of maak ongedaan (Ctrl+Z).</translation>
    </message>
    <message>
        <source>When to use it</source>
        <translation>Wanneer gebruiken</translation>
    </message>
    <message>
        <source>After Autocorrectborders or the GRB Updater, when you have reviewed the CORRECTION layer and want to bring the accepted geometries back to your own layer.</source>
        <translation>Na Autocorrectborders of de GRB Updater, als je de CORRECTION-laag hebt nagekeken en de aanvaarde geometrieën terug naar je eigen laag wilt brengen.</translation>
    </message>
    <message>
        <source>More information</source>
        <translation>Meer informatie</translation>
    </message>
    <message>
        <source>GRB Updater (Flanders)</source>
        <translation>GRB Updater (Vlaanderen)</translation>
    </message>
    <message>
        <source>Flanders (GRB)</source>
        <translation>Vlaanderen (GRB)</translation>
    </message>
    <message>
        <source>Update a layer to the current GRB and list what changed.</source>
        <translation>Werk een laag bij naar het huidige GRB en toon wat er wijzigde.</translation>
    </message>
    <message>
        <source>Reference (GRB)</source>
        <translation>Referentie (GRB)</translation>
    </message>
    <message>
        <source>Copy geometries</source>
        <translation>Geometrieën kopiëren</translation>
    </message>
    <message>
        <source>Generic</source>
        <translation>Algemeen</translation>
    </message>
    <message>
        <source>Copy accepted geometries from a CORRECTION layer to the original layer.</source>
        <translation>Kopieer aanvaarde geometrieën van een CORRECTION-laag naar de originele laag.</translation>
    </message>
    <message>
        <source>Thematic ID (unique, same field name in both layers)</source>
        <translation>Thematische ID (uniek, dezelfde veldnaam in beide lagen)</translation>
    </message>
    <message>
        <source>Thematic layer</source>
        <translation>Thematische laag</translation>
    </message>
    <message>
        <source>Thematic ID (unique)</source>
        <translation>Thematische ID (uniek)</translation>
    </message>
    <message>
        <source>Relevant distance (m)</source>
        <translation>Relevante afstand (m)</translation>
    </message>
    <message>
        <source>Prediction strategy</source>
        <translation>Voorspellingsstrategie</translation>
    </message>
    <message>
        <source>Full reference strategy</source>
        <translation>Strategie volledige referentie</translation>
    </message>
    <message>
        <source>Processor</source>
        <translation>Processor</translation>
    </message>
    <message>
        <source>Open domain strategy</source>
        <translation>Strategie open domein</translation>
    </message>
    <message>
        <source>Snap strategy</source>
        <translation>Snapstrategie</translation>
    </message>
    <message>
        <source>Threshold overlap (%)</source>
        <translation>Drempel overlap (%)</translation>
    </message>
    <message>
        <source>Metadata field (optional, from an earlier run)</source>
        <translation>Metadataveld (optioneel, van een eerdere run)</translation>
    </message>
    <message>
        <source>Work folder</source>
        <translation>Werkmap</translation>
    </message>
    <message>
        <source>Review percentage (%)</source>
        <translation>Reviewpercentage (%)</translation>
    </message>
    <message>
        <source>Generate CORRECTION layer (review workflow)</source>
        <translation>CORRECTION-laag maken (review-werkwijze)</translation>
    </message>
    <message>
        <source>Load created layers in QGIS project</source>
        <translation>Gemaakte lagen in het QGIS-project laden</translation>
    </message>
    <message>
        <source>Write extra brdr log</source>
        <translation>Extra brdr-log schrijven</translation>
    </message>
    <message>
        <source>Generate NOT_CHANGED layer</source>
        <translation>NOT_CHANGED-laag maken</translation>
    </message>
</context>
<context>
    <name>brdrQReview</name>
    <message>
        <location filename="../brdrq_review.py" line="1"/>
        <source>The reference of this run ('{0}') is not available in the FeatureAligner; choose a reference in its settings.</source>
        <translation>De referentie van deze run ('{0}') is niet beschikbaar in de FeatureAligner; kies een referentie in de instellingen.</translation>
    </message>
    <message>
        <location filename="../brdrq_review.py" line="1"/>
        <source>The local reference layer of this run is not available; choose a reference in the FeatureAligner settings.</source>
        <translation>De lokale referentielaag van deze run is niet beschikbaar; kies een referentie in de instellingen van de FeatureAligner.</translation>
    </message>
    <message>
        <location filename="../brdrq_review.py" line="1"/>
        <source>The thematic layer of this run is no longer in the project.</source>
        <translation>De thematische laag van deze run zit niet meer in het project.</translation>
    </message>
    <message>
        <location filename="../brdrq_review.py" line="1"/>
        <source>There is no RESULT feature to review (layer removed or empty).</source>
        <translation>Er is geen RESULT-object om na te kijken (laag verwijderd of leeg).</translation>
    </message>
    <message>
        <location filename="../brdrq_review.py" line="1"/>
        <source>Feature '{0}' was not found in the thematic layer.</source>
        <translation>Object '{0}' is niet gevonden in de thematische laag.</translation>
    </message>
    <message>
        <location filename="../brdrq_review.py" line="1"/>
        <source>The local reference layer of this run is no longer in the project.</source>
        <translation>De lokale referentielaag van deze run zit niet meer in het project.</translation>
    </message>
    <message>
        <location filename="../brdrq_review.py" line="1"/>
        <source>Review in FeatureAligner</source>
        <translation>Nakijken in FeatureAligner</translation>
    </message>
    <message>
        <location filename="../brdrq_review.py" line="1"/>
        <source>Bulk run finished.</source>
        <translation>Bulkberekening klaar.</translation>
    </message>
</context>
</TS>
