// Custom Application Logic (Self Serve, Projekt maximo-mcp-tools)
// CXSWANTRAG: Software-Lookup mit Bildern. Fuer Felder mit Table-Domain CXSWLOOKUP bzw. Lookup CXSWCATLOOKUP4
// oeffnet die Lupe statt des Standard-Lookups den Dialog cx_sw_img_lookup (Liste mit Bild, Name, Beschreibung).
// Daten: Automation Script CXSWLOOKUPIMG (TLOAMSOFTWARE mit IMGLIB-Bild als data-URL).
// Unter dem Feld erscheint das Bild der gewaehlten Software (item.cxImage am Feld, Quelle app.state.cxSwImages).
// Alle anderen Lookups laufen unveraendert ueber OfferingController.bindLookupData.
// Reiter "Bereits zugeordnete Lizenzen": Liste aus Script CXSWLICENSES fuer die Person aus "Beantragt fuer".
// Statictexts der Angebote (rich-text-viewer emrvd) ohne weisse Box und ohne Mindesthoehe 150px (CSS unten).

// Bedingte Felder: Zielfeld nur sichtbar und Pflicht, wenn das Bedingungsfeld den Wert hat.
// Self Serve prueft beim Absenden requiredModel && !hiddenModel und schickt die Flags mit jedem CDUICRUPDATE an den Server.
const CX_RULES = [
  { when: 'CX_SWANTRAG_LOCAL', equals: 'Yes', target: 'CX_SWANTRAG_ASSET' } // CXSWANTRAG: Lokale Installation
];

class AppCustomizations {
  applicationInitialized(app) {
    this.app = app;
    this.app.state.cxSwImages = {};
    this.cxInjectCss();
  }

  cxInjectCss() {
    try {
      if (document.getElementById('cx-selfserve-css')) return;
      const st = document.createElement('style');
      st.id = 'cx-selfserve-css';
      st.textContent =
        '[id^="emrvd["][id$="-richtextViewer-container"] .editor-inner{background:transparent !important}' +
        '[id^="emrvd["][id$="-richtextViewer-container"] .editor-input{min-height:0 !important;padding:0.25rem 0 !important}';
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
    }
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
        const r = origTab(e);
        self.cxTabChanged(page, e).catch(err => console.log('CXSWLICENSES', err));
        return r;
      };
    }
    ['updateOfferingAttributes', 'updateOfferingAttributesDS'].forEach(fn => {
      if (typeof ctrl[fn] !== 'function') return;
      const o = ctrl[fn].bind(ctrl);
      ctrl[fn] = async function (...args) {
        const r = await o(...args);
        self.cxApplyRules(page);
        // Beim Laden fuellt Self Serve die Felder teils erst danach: nachziehen.
        [300, 1000, 3000].forEach(ms => setTimeout(() => self.cxApplyRules(page), ms));
        return r;
      };
    });
    ctrl.cxSelectSoftware = sw => self.cxSelectSoftware(page, sw);
    ctrl.cxCloseSoftwareLookup = () => self.cxCloseSoftwareLookup(page);
    ctrl.cxPatched = true;
  }

  async cxTabChanged(page, index) {
    const tabs = page.datasources.dynamicTabDS ? page.datasources.dynamicTabDS.getItems() : [];
    const tab = tabs.find(t => t.index === index - 1);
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
