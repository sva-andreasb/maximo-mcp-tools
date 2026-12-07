// Custom Application Logic (Self Serve, Projekt maximo-mcp-tools)
// CXSWANTRAG: Software-Lookup mit Bildern. Fuer Felder mit Table-Domain CXSWLOOKUP bzw. Lookup CXSWCATLOOKUP4
// oeffnet die Lupe statt des Standard-Lookups den Dialog cx_sw_img_lookup (Liste mit Bild, Name, Beschreibung).
// Daten: Automation Script CXSWLOOKUPIMG (TLOAMSOFTWARE mit IMGLIB-Bild als data-URL).
// Unter dem Feld erscheint das Bild der gewaehlten Software (item.cxImage am Feld, Quelle app.state.cxSwImages).
// Alle anderen Lookups laufen unveraendert ueber OfferingController.bindLookupData.
// Reiter "Bereits zugeordnete Lizenzen": Liste aus Script CXSWLICENSES fuer die Person aus "Beantragt fuer".
// Statictexts der Angebote (rich-text-viewer emrvd) ohne weisse Box und ohne Mindesthoehe 150px (CSS unten).
// CXLICOFF: Reiter "Marked as Yes or unworked"/"Marked as No" zeigen Tabellen aus Script CXLICOFFAPI (Entwurfs-SR page.state.ticketID),
// mit Mehrfachauswahl, Ja/Nein je Zeile, Mark as Yes/No und Save and refresh. Absenden wie bisher ueber CXLICOFFSRCHANGES.
// CXFEA: editierbare Positionsliste (Anzahl, Beschreibung, Preis, Zeile hinzufuegen/loeschen, Summe) aus Script CXFEAAPI.
// Zwei Spalten fuer die Angebotsfelder ab 1056px (CSS aus two-columns.css, versteckte Felder bekommen cx-empty).

// Bedingte Felder: Zielfeld nur sichtbar und Pflicht, wenn das Bedingungsfeld den Wert hat.
// Self Serve prueft beim Absenden requiredModel && !hiddenModel und schickt die Flags mit jedem CDUICRUPDATE an den Server.
// Quelle: apps/SELFSERVE/custom/two-columns.css (beim Aendern hier nachziehen)
const CX_TWO_COLUMNS_CSS = "@media (min-width: 1056px) { .infinite-loader:has(> [id^=\"q9p4w[\"]) { display: flex !important; flex-wrap: wrap; column-gap: 2rem; align-items: flex-start; max-width: 1200px; } .infinite-loader > [id^=\"q9p4w[\"] { width: calc(50% - 1rem); box-sizing: border-box; } .infinite-loader > [id^=\"q9p4w[\"]:has([id$=\"-richtextViewer-container\"]), .infinite-loader > [id^=\"q9p4w[\"]:has(textarea), .infinite-loader > [id^=\"q9p4w[\"]:has(table) { width: 100%; } .infinite-loader > [id^=\"q9p4w[\"].cx-empty { flex: 0 0 0 !important; width: 0 !important; height: 0 !important; overflow: hidden !important; margin: 0 !important; padding: 0 !important; } .infinite-loader > [id^=\"q9p4w[\"] .mx--adaptive-row > .mx--adaptive-column:first-child { flex: 0 0 100% !important; max-width: 100% !important; width: 100% !important; } .infinite-loader > [id^=\"q9p4w[\"]:has([id$=\"-richtextViewer-container\"]) .mx--adaptive-row > .mx--adaptive-column:first-child { max-width: 100% !important; } }";

const CX_RULES = [
  { when: 'CX_SWANTRAG_LOCAL', equals: 'Yes', target: 'CX_SWANTRAG_ASSET' } // CXSWANTRAG: Lokale Installation
];

// Angebotsweise Oberflaeche: Reiter "Offering Details" weg (erster eigener Reiter wird geoeffnet),
// Tabelle "Add Building" (Custom-Tabellen des Dialogs) und Anhaenge ausblenden.
const CX_OFFER_UI = {
  CXLICOFF: { hideDetailsTab: true, noTable: true, noAttach: true }
};

class AppCustomizations {
  applicationInitialized(app) {
    this.app = app;
    this.app.state.cxSwImages = {};
    this.cxInjectCss();
    this.cxStartEmptyMarker();
  }

  // Markiert Feld-Eintraege ohne sichtbaren Inhalt (versteckte Felder), damit sie im Zwei-Spalten-Raster keinen Platz belegen.
  cxStartEmptyMarker() {
    try {
      let pending = false;
      const mark = () => {
        pending = false;
        document.querySelectorAll('[id^="q9p4w["]').forEach(e => {
          // Sichtbarkeit ohne das eigene cx-empty pruefen: kein Vorfahr bis e ist display:none
          const shown = x => { for (let n = x; n && n !== e; n = n.parentElement) { if (getComputedStyle(n).display === 'none') return false; } return true; };
          const vis = [...e.querySelectorAll('input,textarea,[role=button],p,label,img,table')].some(shown);
          if (e.classList.contains('cx-empty') === vis) e.classList.toggle('cx-empty', !vis);
        });
      };
      const obs = new MutationObserver(() => { if (!pending) { pending = true; setTimeout(mark, 150); } });
      obs.observe(document.body, { childList: true, subtree: true, attributes: true, attributeFilter: ['style', 'class', 'hidden'] });
    } catch (e) { console.log('cx marker', e); }
  }

  cxInjectCss() {
    try {
      if (document.getElementById('cx-selfserve-css')) return;
      const st = document.createElement('style');
      st.id = 'cx-selfserve-css';
      st.textContent =
        '[id^="emrvd["][id$="-richtextViewer-container"] .editor-inner{background:transparent !important}' +
        '[id^="emrvd["][id$="-richtextViewer-container"] .editor-input{min-height:0 !important;padding:0.25rem 0 !important}' +
        CX_TWO_COLUMNS_CSS;
      document.head.appendChild(st);
    } catch (e) { console.log('cx css', e); }
  }

  pageInitialized(page, app) {
    if (page && page.name === 'offering') this.cxPatch(page);
  }

  pageResumed(page, app) {
    if (page && page.name === 'offering') {
      this.cxPatch(page);
      this.cxLoadSoftware(page).catch(e => console.log('CXSWLOOKUPIMG', e));
      [2000, 5000, 10000, 20000].forEach(ms => setTimeout(() => this.cxApplyRules(page), ms));
      this.cxFeaStart(page);
      this.cxOfferUiStart(page);
    }
  }

  cxOfferUiStart(page) {
    // Zustand der Angebots-Anpassungen beim Oeffnen jedes Angebots zuruecksetzen (die Seite wird wiederverwendet).
    page.state.cxLoTab = '';
    page.state.cxLo_yes = [];
    page.state.cxLo_no = [];
    page.state.cxShowLic = false;
    page.state.cxNoTable = false;
    page.state.cxNoAttach = false;
    page.cxTabShift = 0;
    if (page.cxUiTimer) clearInterval(page.cxUiTimer);
    let tries = 0;
    page.cxUiTimer = setInterval(() => {
      tries++;
      const itemnum = String(page.state.itemnum || '').toUpperCase();
      const tabsDs = page.datasources.dynamicTabDS;
      const tabs = tabsDs ? tabsDs.getItems() : [];
      // Reiter erst anfassen, wenn sie mit Labels geladen sind (anfangs steht ein leerer Platzhalter drin)
      if (itemnum && tabs.length > 1 && tabs.every(t => t.label)) {
        clearInterval(page.cxUiTimer);
        const cfg = CX_OFFER_UI[itemnum];
        if (cfg) this.cxOfferUiApply(page, cfg).catch(e => console.log('cx ui', e));
      } else if (tries > 60) clearInterval(page.cxUiTimer);
    }, 500);
  }

  async cxOfferUiApply(page, cfg) {
    page.state.cxNoTable = !!cfg.noTable;
    page.state.cxNoAttach = !!cfg.noAttach;
    if (!cfg.hideDetailsTab) return;
    const ds = page.datasources.dynamicTabDS;
    const tabs = ds.getItems();
    const det = tabs.find(t => t.label === page.state.offeringDetailsText || /^(Offering Details|Details des Angebots)$/i.test(t.label || ''));
    if (!det) return;
    const rest = tabs.filter(t => t !== det).map(t => Object.assign({}, t));
    if (!rest.length) return;
    // Nur ein fuehrender Reiter wird unterstuetzt (Offering Details steht immer vorne).
    if (tabs.indexOf(det) !== 0) return;
    page.state.activetab = rest;
    await ds.load({ src: rest, noCache: true });
    page.cxTabShift = 1;
    page.state.selectedTabIndex = 0;
    const ctrl = this.cxController(page);
    if (ctrl && ctrl.showSelectedTab) ctrl.showSelectedTab(0);
  }

  cxController(page) {
    const list = page.controllers || page._controllers || [];
    return list.find(c => c && typeof c.bindLookupData === 'function');
  }

  cxPatch(page) {
    const ctrl = this.cxController(page);
    if (!ctrl || ctrl.cxPatched) return;
    const self = this;
    const orig = ctrl.bindLookupData.bind(ctrl);
    ctrl.bindLookupData = async function (item, ev) {
      if (self.cxIsSoftware(item)) return self.cxOpenSoftwareLookup(page, item);
      return orig(item, ev);
    };
    if (typeof ctrl.showSelectedTab === 'function') {
      const origTab = ctrl.showSelectedTab.bind(ctrl);
      ctrl.showSelectedTab = function (e) {
        // Die Reiterleiste meldet die Position. Ist vorne ein Reiter ausgeblendet (CX_OFFER_UI), um diesen versetzen.
        if (typeof e === 'number' && page.cxTabShift) e = e + page.cxTabShift;
        const r = origTab(e);
        self.cxTabChanged(page, e).catch(err => console.log('CXSWLICENSES', err));
        return r;
      };
    }
    ['updateOfferingAttributes', 'updateOfferingAttributesDS'].forEach(fn => {
      if (typeof ctrl[fn] !== 'function') return;
      const o = ctrl[fn].bind(ctrl);
      ctrl[fn] = async function (...args) {
        if (fn === 'updateOfferingAttributesDS') self.cxKeepClientDates(args[0], args[1]);
        const r = await o(...args);
        self.cxApplyRules(page);
        // Beim Laden fuellt Self Serve die Felder teils erst danach: nachziehen.
        [300, 1000, 3000].forEach(ms => setTimeout(() => self.cxApplyRules(page), ms));
        return r;
      };
    });
    ctrl.cxSelectSoftware = sw => self.cxSelectSoftware(page, sw);
    ctrl.cxLoSetRow = arg => self.cxLoRun(page, 'set', { table: arg.table, id: String(arg.id), field: arg.field, value: arg.value ? '1' : '0' });
    ctrl.cxLoMark = field => self.cxLoMark(page, field);
    ctrl.cxLoSave = () => self.cxLoRun(page, 'save', {});
    // Vor dem Absenden noch nicht gesendete Positions-Eingaben speichern.
    if (typeof ctrl.submit === 'function') {
      const origSubmit = ctrl.submit.bind(ctrl);
      ctrl.submit = async function (...args) {
        await self.cxFeaFlush(page);
        // CXFEA: Pflichtpruefung schon im Browser. Lehnt erst der Server ab (CXOFFFEA_SUBMIT), ist der Entwurf danach weg
        // und ein zweites Absenden scheitert mit "there is no Service Request to be submitted".
        const msg = self.cxFeaPrecheck(page);
        if (msg) {
          page.state.isNotificationShow = true;
          page.state.notificationMsg = msg;
          try { window.scrollTo(0, 300); } catch (e) {}
          return;
        }
        page.state.isNotificationShow = false;
        return origSubmit(...args);
      };
    }
    ctrl.cxFeaAdd = async () => { await self.cxFeaFlush(page); return self.cxFeaRun(page, 'add', {}); };
    ctrl.cxFeaDelete = async id => { await self.cxFeaFlush(page); return self.cxFeaRun(page, 'delete', { id: String(id) }); };
    ctrl.cxFeaChange = arg => self.cxFeaChange(page, arg);
    ctrl.cxCloseSoftwareLookup = () => self.cxCloseSoftwareLookup(page);
    ctrl.cxPatched = true;
  }

  async cxTabChanged(page, index) {
    const tabs = page.datasources.dynamicTabDS ? page.datasources.dynamicTabDS.getItems() : [];
    const tab = tabs.find(t => t.index === index - 1);
    const label = (tab && tab.label) || '';
    // Nur fuer CXLICOFF: Self Serve nutzt dieselbe Seite fuer alle Angebote, Zustand darf nicht mitwandern.
    const isLo = String(page.state.itemnum || '').toUpperCase() === 'CXLICOFF';
    const lo = !isLo ? '' : (/^Marked as Yes/i.test(label) ? 'YES' : (/^Marked as No/i.test(label) ? 'NO' : ''));
    page.state.cxLoTab = lo;
    if (lo) this.cxLoRun(page, 'load', {}).catch(err => console.log('CXLICOFFAPI', err));
    const show = !!(tab && /zugeordnete Lizenzen/i.test(tab.label || ''));
    page.state.cxShowLic = show;
    if (!show) return;
    const items = page.datasources.offeringAttributesMetadata_ds.getItems();
    const pers = items.find(t => /affectedperson/i.test(t.name || '') || t.label === 'Beantragt für');
    const pid = pers && pers.value ? String(pers.value) : '';
    page.state.cxLicTitle = pid ? 'Zugeordnete Lizenzen von ' + pid : 'Bitte zuerst „Beantragt für“ ausfüllen.';
    page.state.cxLicCount = 0;
    if (!pid) return;
    const res = await this.app.client.restclient.get('script/CXSWLICENSES', { query: { personid: pid } });
    const list = (res && res.items) || [];
    page.state.cxLicItems = list;
    await page.datasources.cx_lic_ds.load({ src: list, noCache: true });
    page.state.cxLicCount = list.length;
    if (!list.length) page.state.cxLicTitle = 'Für ' + pid + ' sind keine Lizenzen zugeordnet.';
  }

  // ---- CXLICOFF
  async cxLoRun(page, action, params) {
    if (String(page.state.itemnum || '').toUpperCase() !== 'CXLICOFF') { page.state.cxLoTab = ''; return; }
    const ticketid = page.state.ticketID;
    if (!ticketid) { page.state.cxLoInfo = 'Der Antrag wird noch angelegt, bitte kurz warten.'; return; }
    page.state.cxLoBusy = true;
    try {
      const body = Object.assign({ action, ticketid: String(ticketid) }, params);
      const res = await this.app.client.restclient.post('script/CXLICOFFAPI', { body });
      if (!res || !res.ok) {
        page.state.cxLoInfo = 'Fehler: ' + ((res && res.error) || 'keine Antwort');
        return res;
      }
      await this.cxLoShow(page, res.state);
      if (action === 'save') this.app.toast('Gespeichert, ' + (res.moved || 0) + ' Zeilen verschoben.', 'success');
      return res;
    } finally {
      page.state.cxLoBusy = false;
    }
  }

  async cxLoShow(page, state) {
    const map = r => ({ _id: r.id, description: r.description, yes: !!r.yes, no: !!r.no });
    const yes = ((state && state.yes) || []).map(map);
    const no = ((state && state.no) || []).map(map);
    page.state.cxLo_yes = yes;
    page.state.cxLo_no = no;
    await page.datasources.cx_lo_yes_ds.load({ src: yes, noCache: true });
    await page.datasources.cx_lo_no_ds.load({ src: no, noCache: true });
    const n = page.state.cxLoTab === 'NO' ? no.length : yes.length;
    page.state.cxLoInfo = n + ' Einträge. Zeilen markieren und „Mark as Yes“ oder „Mark as No“ wählen, oder Ja/Nein je Zeile setzen. „Save and refresh“ sortiert die Zeilen in die passenden Reiter.';
  }

  async cxLoMark(page, field) {
    const table = page.state.cxLoTab;
    const ds = table === 'NO' ? page.datasources.cx_lo_no_ds : page.datasources.cx_lo_yes_ds;
    const sel = (ds.getSelectedItems ? ds.getSelectedItems() : []) || [];
    if (!sel.length) { this.app.toast('Bitte zuerst Zeilen markieren.', 'warning'); return; }
    const res = await this.cxLoRun(page, 'mark', { table, ids: sel.map(i => i._id).join(','), field });
    try { ds.clearSelections && ds.clearSelections(); } catch (e) {}
    return res;
  }

  // ---- CXFEA
  // Die Positionsliste gilt nur fuer das Angebot CXFEA. Die Entwurfs-SR (page.state.ticketID) entsteht erst nach dem Laden der Seite.
  cxFeaStart(page) {
    page.state.cxFeaOn = false;
    page.state.cxFeaRows = [];
    page.state.cxFeaTotal = '';
    if (page.cxFeaTimer) clearInterval(page.cxFeaTimer);
    let tries = 0;
    page.cxFeaTimer = setInterval(() => {
      tries++;
      const isFea = String(page.state.itemnum || '').toUpperCase() === 'CXFEA';
      if (isFea && page.state.ticketID) {
        clearInterval(page.cxFeaTimer);
        page.state.cxFeaOn = true;
        this.cxFeaRun(page, 'load', {}).catch(err => console.log('CXFEAAPI', err));
      } else if (tries > 60) {
        clearInterval(page.cxFeaTimer);
      }
    }, 500);
  }

  async cxFeaRun(page, action, params) {
    const ticketid = page.state.ticketID;
    if (!ticketid) return;
    // Beim Tippen (set) die Buttons nicht sperren und die Liste nicht neu laden: sonst verliert das Eingabefeld den Fokus.
    const quiet = action === 'set';
    if (!quiet) page.state.cxFeaBusy = true;
    try {
      const body = Object.assign({ action, ticketid: String(ticketid) }, params);
      const res = await this.app.client.restclient.post('script/CXFEAAPI', { body });
      if (!res || !res.ok) {
        page.state.cxFeaInfo = 'Fehler: ' + ((res && res.error) || 'keine Antwort');
        return res;
      }
      page.state.cxFeaInfo = '';
      if (quiet) this.cxFeaUpdateInPlace(page, res.state); else await this.cxFeaShow(page, res.state);
      return res;
    } finally {
      if (!quiet) page.state.cxFeaBusy = false;
    }
  }

  // Nur Summen und Gesamtbetrag aktualisieren, Eingabefelder bleiben unangetastet (Fokus bleibt erhalten).
  cxFeaUpdateInPlace(page, state) {
    const rows = (state && state.rows) || [];
    const byId = {};
    rows.forEach(r => { byId[String(r.id)] = r; });
    (page.state.cxFeaRows || []).forEach(r => { const n = byId[String(r._id)]; if (n) r.sum = n.sum; });
    page.datasources.cx_fea_ds.getItems().forEach(it => { const n = byId[String(it._id)]; if (n && it.sum !== n.sum) it.sum = n.sum; });
    page.state.cxFeaTotal = (state && state.total) || '0.00';
    const meta = page.datasources.offeringAttributesMetadata_ds;
    if (meta) {
      meta.getItems().forEach(t => {
        if (t.name === 'CXFEA_GESAMTBRUTTO') { t.value = (state && state.total) || ''; t.hiddenModel = true; t.requiredModel = false; }
        if (t.name === 'CXFEA_GERMANBRUTTO') { t.value = (state && state.totalGerman) || ''; }
      });
    }
  }

  async cxFeaShow(page, state) {
    const rows = ((state && state.rows) || []).map(r => ({ _id: r.id, description: r.description, amount: r.amount, price: r.price, sum: r.sum }));
    page.state.cxFeaRows = rows;
    page.state.cxFeaTotal = (state && state.total) || '0.00';
    await page.datasources.cx_fea_ds.load({ src: rows, noCache: true });
    // Summenfelder des Angebots mit dem Serverwert belegen und ausblenden: der Client schickt sie sonst leer zurueck.
    const meta = page.datasources.offeringAttributesMetadata_ds;
    if (meta) {
      meta.getItems().forEach(t => {
        if (t.name === 'CXFEA_GESAMTBRUTTO') { t.value = (state && state.total) || ''; t.hiddenModel = true; t.requiredModel = false; }
        if (t.name === 'CXFEA_GERMANBRUTTO') { t.value = (state && state.totalGerman) || ''; }
      });
    }
  }

  // Aenderungen nur senden, wenn sich der Wert wirklich geaendert hat (on-change feuert auch beim Neuladen der Liste).
  async cxFeaChange(page, arg) {
    const evt = arg && arg.evt;
    const raw = evt && evt.target ? evt.target.value : (evt && evt.value);
    if (raw === undefined || raw === null) return;
    const row = (page.state.cxFeaRows || []).find(r => String(r._id) === String(arg.id));
    if (row && String(row[arg.field]) === String(raw)) return;
    if (row) row[arg.field] = String(raw);
    // Erst senden, wenn 600 ms nicht getippt wurde (on-change feuert je Tastendruck).
    page.cxFeaPending = page.cxFeaPending || {};
    const key = arg.id + ':' + arg.field;
    clearTimeout(page.cxFeaPending[key]);
    page.cxFeaPending[key] = setTimeout(() => {
      delete page.cxFeaPending[key];
      this.cxFeaRun(page, 'set', { id: String(arg.id), field: arg.field, value: String(raw) }).catch(e => console.log('CXFEAAPI', e));
    }, 600);
  }

  // Gleiche Pruefungen wie CXOFFFEA_SUBMIT, aber vor dem Senden. Liefert die Meldung oder ''.
  cxFeaPrecheck(page) {
    if (String(page.state.itemnum || '').toUpperCase() !== 'CXFEA') return '';
    const items = (page.datasources.offeringAttributesMetadata_ds && page.datasources.offeringAttributesMetadata_ds.getItems()) || [];
    // Begruendungsfeld: nach Attribut, sonst nach Label, aber keine Ueberschriften/Statictexte (die heissen auch "Begruendung").
    const cands = items.filter(t => !t.isStaticText && !/^(section|plainhtml|hidden)$/.test(t.type || '') &&
      (/pmscreporteddetails|description_longdescription/i.test(t.name || '') || /^Begr(ü|ue)ndung/i.test(t.label || '')));
    // text-area bindet an item.tablevalue (so schickt Self Serve es auch beim Absenden), Textfelder an item.value
    const hasReason = cands.some(t => String(t.tablevalue || t.value || '').replace(/<[^>]*>/g, '').trim());
    if (cands.length && !hasReason) return 'Bitte geben Sie eine Begründung ein';
    const pending = page.datasources.offeringAttachmentDS;
    const nPending = pending && pending.dataAdapter ? pending.dataAdapter.items.length : 0;
    let nStored = 0;
    // attachmentResourceSR enthaelt die SR selbst; schon gespeicherte Anhaenge stehen in deren doclinks.
    try {
      const ds = this.app.findDatasource('attachmentResourceSR');
      (ds ? ds.getItems() : []).forEach(sr => { const d = sr && sr.doclinks; nStored += Array.isArray(d) ? d.length : (d && Array.isArray(d.member) ? d.member.length : 0); });
    } catch (e) {}
    if (!nPending && !nStored) return 'Bitte hängen Sie die Rechnungsbelege unter "Rechnungsbeleg anhängen" an.';
    return '';
  }

  // Offene Eingaben sofort senden (vor Hinzufuegen, Loeschen und Absenden).
  async cxFeaFlush(page) {
    const p = page.cxFeaPending || {};
    const keys = Object.keys(p);
    if (!keys.length) return;
    keys.forEach(k => clearTimeout(p[k]));
    page.cxFeaPending = {};
    for (const k of keys) {
      const [id, field] = k.split(':');
      const row = (page.state.cxFeaRows || []).find(r => String(r._id) === id);
      if (row) await this.cxFeaRun(page, 'set', { id, field, value: String(row[field]) });
    }
  }

  // Datumsfelder: Der Server antwortet bei CDUICRUPDATE mit dem Datum im Kurzformat des Benutzers (z. B. 24.12.26 oder 12/1/26).
  // Self Serve liest das als Jahr/Monat/Tag und zeigt 26.12.24 (Jahr 2024). Ist im Browser schon ein Wert gesetzt,
  // behalten wir ihn: der Server hat ihn ja gerade von uns bekommen.
  cxKeepClientDates(resp, ds) {
    try {
      const rows = resp && resp['spi:pmscitemdialog'];
      if (!rows || !ds || !ds.getItems) return;
      const items = ds.getItems();
      rows.forEach(r => {
        if (!r || !r.datevalue) return;
        const it = items.find(i => i.name === r['spi:offeringattr'] && i.type === 'calendar');
        if (it && it.value) r.datevalue = it.value;
      });
    } catch (e) { console.log('cx dates', e); }
  }

  cxApplyRules(page) {
    const ds = page && page.datasources && page.datasources.offeringAttributesMetadata_ds;
    if (!ds) return;
    const items = ds.getItems();
    CX_RULES.forEach(rule => {
      const w = items.find(i => i.name === rule.when);
      const t = items.find(i => i.name === rule.target);
      if (!w || !t) return;
      const on = String(w.value || '') === rule.equals;
      t.hiddenModel = !on;
      t.requiredModel = on;
      if (!on) { t.invalid = false; try { ds.clearWarnings(t, 'value'); } catch (e) {} }
    });
  }

  cxIsSoftware(item) {
    if (!item) return false;
    const s = [item.domain, item.lookup, item.dialogid].join(' ').toUpperCase();
    return s.indexOf('CXSWLOOKUP') >= 0 || s.indexOf('CXSWCATLOOKUP4') >= 0;
  }

  async cxLoadSoftware(page) {
    const res = await this.app.client.restclient.get('script/CXSWLOOKUPIMG', { query: {} });
    const items = (res && res.items) || [];
    const map = {};
    items.forEach(i => { if (i.image) map[i.swname] = i.image; });
    this.app.state.cxSwImages = map;
    this.cxRefreshImages(page);
    return items;
  }

  cxRefreshImages(page) {
    const ds = page && page.datasources && page.datasources.offeringAttributesMetadata_ds;
    if (!ds) return;
    const map = this.app.state.cxSwImages || {};
    ds.getItems().forEach(t => {
      if (this.cxIsSoftware(t)) t.cxImage = map[t.value] || '';
    });
  }

  async cxOpenSoftwareLookup(page, item) {
    this.cxItem = item;
    this.app.state.pageLoading = true;
    try {
      const items = await this.cxLoadSoftware(page);
      page.state.cxSwItems = items;
      const ds = page.findDatasource ? page.findDatasource('cx_sw_img_ds') : this.app.findDatasource('cx_sw_img_ds');
      await ds.load({ src: items, noCache: true });
      this.app.showDialog('cx_sw_img_lookup');
    } finally {
      this.app.state.pageLoading = false;
    }
  }

  cxSelectSoftware(page, sw) {
    const item = this.cxItem;
    if (!item || !sw) return;
    const ds = page.datasources.offeringAttributesMetadata_ds;
    ds.getItems().forEach(t => {
      if (t.label === item.label) { t.value = sw.swname; t.cxImage = sw.image || ''; }
    });
    this.cxCloseSoftwareLookup(page);
  }

  cxCloseSoftwareLookup(page) {
    const d = page.findDialog ? page.findDialog('cx_sw_img_lookup') : null;
    if (d) d.closeDialog();
  }

  // Rueckfall, falls Ereignisse der Seite an App-Controller weitergereicht werden
  cxSelectSoftwareFromApp(sw) { this.cxSelectSoftware(this.app.currentPage, sw); }
}

export default AppCustomizations;
