// Custom Application Logic (Self Serve, Projekt maximo-mcp-tools)
// CXSWANTRAG: Software-Lookup mit Bildern. Fuer Felder mit Table-Domain CXSWLOOKUP bzw. Lookup CXSWCATLOOKUP4
// oeffnet die Lupe statt des Standard-Lookups den Dialog cx_sw_img_lookup (Liste mit Bild, Name, Beschreibung).
// Daten: Automation Script CXSWLOOKUPIMG (TLOAMSOFTWARE mit IMGLIB-Bild als data-URL).
// Unter dem Feld erscheint das Bild der gewaehlten Software (item.cxImage am Feld, Quelle app.state.cxSwImages).
// Alle anderen Lookups laufen unveraendert ueber OfferingController.bindLookupData.

class AppCustomizations {
  applicationInitialized(app) {
    this.app = app;
    this.app.state.cxSwImages = {};
  }

  pageInitialized(page, app) {
    if (page && page.name === 'offering') this.cxPatch(page);
  }

  pageResumed(page, app) {
    if (page && page.name === 'offering') {
      this.cxPatch(page);
      this.cxLoadSoftware(page).catch(e => console.log('CXSWLOOKUPIMG', e));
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
    ctrl.cxSelectSoftware = sw => self.cxSelectSoftware(page, sw);
    ctrl.cxCloseSoftwareLookup = () => self.cxCloseSoftwareLookup(page);
    ctrl.cxPatched = true;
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
