(() => {
  const loginScreen = document.querySelector('#login-screen');
  const homeScreen = document.querySelector('#home-screen');
  const createScreen = document.querySelector('#create-screen');
  const inspectionScreen = document.querySelector('#inspection-screen');
  const adminScreen = document.querySelector('#admin-screen');

  const userBar = document.querySelector('#user-bar');
  const activeUserLabel = document.querySelector('#active-user-label');
  const avatarWrap = document.querySelector('#avatar-wrap');
  const avatarButton = document.querySelector('#avatar-button');
  const avatarMenu = document.querySelector('#avatar-menu');
  const adminMenuOption = document.querySelector('#avatar-menu-option-admin');
  const logoutMenuOption = document.querySelector('#avatar-menu-option-logout');
  const loginForm = document.querySelector('#login-form');
  const loginEmail = document.querySelector('#login-email');
  const loginPassword = document.querySelector('#login-password');
  const loginMessage = document.querySelector('#login-message');
  const passwordResetForm = document.querySelector('#password-reset-form');
  const resetConfirmPassword = document.querySelector('#reset-confirm-password');
  const resetNewPassword = document.querySelector('#reset-new-password');

  const inspectionTasksBody = document.querySelector('#inspection-tasks-body');
  const inspectionTasksMessage = document.querySelector('#inspection-tasks-message');
  const checklistContainer = document.querySelector('#inspection-checklist');
  const checklistMessage = document.querySelector('#checklist-message');
  const checklistProgress = document.querySelector('#checklist-progress');
  const checklistSaves = new Set();
  const adminTabs = [...document.querySelectorAll('#admin-screen [role=tab]')];
  const panelTypesBody = document.querySelector('#panel-types-body');
  const addPanelTypeForm = document.querySelector('#add-panel-type-form');
  const panelTypeName = document.querySelector('#panel-type-name');
  const addPanelTypeButton = document.querySelector('#add-panel-type');
  const panelTypeMessage = document.querySelector('#panel-type-message');
  const openAdminAddUserButton = document.querySelector('#open-admin-add-user');
  const saveAdminSettingsButton = document.querySelector('#save-admin-settings');
  const adminDefaultPassword = document.querySelector('#admin-default-password');
  const adminForceResetDefault = document.querySelector('#admin-force-reset-default');
  const adminUsersBody = document.querySelector('#admin-users-body');
  const resetDialog = document.querySelector('#user-reset-dialog');
  const resetCancel = document.querySelector('#user-reset-cancel');
  const resetConfirm = document.querySelector('#user-reset-confirm');
  const adminMessage = document.querySelector('#admin-message');
  const adminAddUserModal = document.querySelector('#admin-add-user-modal');
  const adminAddUserForm = document.querySelector('#admin-add-user-form');
  const adminAddUserId = document.querySelector('#admin-add-user-id');
  const adminAddUserMessage = document.querySelector('#admin-add-user-message');
  const adminAddUserEmail = document.querySelector('#admin-add-user-email');
  const closeAdminAddUserButton = document.querySelector('#close-admin-add-user');
  const cancelAdminAddUserButton = document.querySelector('#cancel-admin-add-user');

  const newInspectionModal = document.querySelector('#new-inspection-modal');
  const newInspectionForm = document.querySelector('#new-inspection-form');
  const newInspectionMessage = document.querySelector('#new-inspection-message');
  const saveNewInspectionButton = document.querySelector('#save-new-inspection');
  const cancelNewInspectionButton = document.querySelector('#cancel-new-inspection');
  let savingNewInspection = false;
  const startCreateButton = document.querySelector('#start-create');
  const homeMenuWrap = document.querySelector('#home-menu-wrap');
  const homeMenuButton = document.querySelector('#home-menu-button');
  const cancelPointsUpload = document.querySelector('#cancel-points-upload');
  const homeLink = document.querySelector('#home-link');
  const refreshInspectionsButton = document.querySelector('#refresh-inspections');
  const inspectionSearch = document.querySelector('#inspection-search');
  const deleteInspectionButton = document.querySelector('#delete-inspection');
  const homeMessage = document.querySelector('#home-message');

  const inspectionName = document.querySelector('#inspection-name');
  const inspectionTabs = [...document.querySelectorAll('#inspection-tabs [role="tab"]')];
  function activateInspectionTab(panelId, focus = false) {
    for (const tab of inspectionTabs) {
      const selected = tab.getAttribute('aria-controls') === panelId;
      tab.setAttribute('aria-selected', String(selected));
      tab.tabIndex = selected ? 0 : -1;
      document.getElementById(tab.getAttribute('aria-controls')).hidden = !selected;
      if (selected && focus) tab.focus();
    }
  }
  window.InspectionNavigation = {
    reveal(element) {
      const panel = element?.closest('.inspection-tab-panel');
      if (panel) activateInspectionTab(panel.id);
    },
  };
  inspectionTabs.forEach((tab, index) => {
    tab.addEventListener('click', () => activateInspectionTab(tab.getAttribute('aria-controls')));
    tab.addEventListener('keydown', event => {
      let next;
      if (event.key === 'ArrowRight') next = (index + 1) % inspectionTabs.length;
      if (event.key === 'ArrowLeft') next = (index + inspectionTabs.length - 1) % inspectionTabs.length;
      if (event.key === 'Home') next = 0;
      if (event.key === 'End') next = inspectionTabs.length - 1;
      if (next === undefined) return;
      event.preventDefault();
      activateInspectionTab(inspectionTabs[next].getAttribute('aria-controls'), true);
    });
  });
  const inspectionStatus = document.querySelector('#inspection-status');
  const inspectionStatusMessage = document.querySelector('#inspection-status-message');
  let savedInspectionStatus = 'Ready';
  let pendingStatusSave = null;
  const reasonsMenu = document.querySelector('#inspection-reasons-menu');
  const reasonCheckboxes = [...document.querySelectorAll('#inspection-reasons-options input')];
  const reasonsSummary = document.querySelector('#inspection-reasons-summary');
  const reasonsMessage = document.querySelector('#inspection-reasons-message');
  let savedInspectionReasons = [];
  let pendingReasonsSave = null;

  function renderInspectionReasons(reasons) {
    reasonCheckboxes.forEach(control => {
      control.checked = reasons.includes(control.value);
      control.disabled = pendingReasonsSave?.id === currentInspectionId;
      fieldBaselines.set(control, control.checked);
    });
    reasonsSummary.textContent = reasons.length ? `${reasons.length} selected` : 'None';
  }
  const acceptedPointsBody = document.querySelector('#accepted-points-body');
  const inspectionPointListSelector = document.querySelector('#inspection-point-list-selector');
  const inspectionMessage = document.querySelector('#inspection-message');
  const saveAllInspectionButton = document.querySelector('#save-all-inspection');
  const inspectionBusyOverlay = document.querySelector('#inspection-busy-overlay');
  const inspectionBusyText = document.querySelector('#inspection-busy-text');
  const inspectionMenuWrap = document.querySelector('#inspection-menu-wrap');
  const inspectionMenuButton = document.querySelector('#inspection-menu-button');
  const inspectionMenu = document.querySelector('#inspection-menu');
  const inspectionMenuDeletePointListOption = document.querySelector('#inspection-menu-option-delete-point-list');
  const inspectionMenuEditNfpaOption = document.querySelector('#inspection-menu-option-edit-nfpa');
  const inspectionMenuToggleMissingOption = document.querySelector('#inspection-menu-option-toggle-missing');
  const inspectionMenuExportPdfOption = document.querySelector('#inspection-menu-option-export-pdf');
  const inspectionMenuClearDatesOption = document.querySelector('#inspection-menu-option-clear-dates');
  const eventHistoryForm = document.querySelector('#event-history-form');
  const chooseEventFileButton = document.querySelector('#choose-event-file');
  const eventFile = document.querySelector('#event-file');
  const eventFileName = document.querySelector('#event-file-name');
  const editTableButton = document.querySelector('#edit-table');
  const saveTableButton = document.querySelector('#save-table');
  const saveEventDatesButton = document.querySelector('#save-event-dates');
  const nfpaDraftModal = document.querySelector('#nfpa-draft-modal');
  const closeNfpaDraftButton = document.querySelector('#close-nfpa-draft');
  const cancelNfpaDraftButton = document.querySelector('#cancel-nfpa-draft');
  const pdfTemplateKeySelect = document.querySelector('#pdf-template-key');
  const refreshPdfTemplateButton = document.querySelector('#refresh-pdf-template');
  const pdfTemplatePreviewFrame = document.querySelector('#pdf-template-preview');
  const pdfTemplateFieldsContainer = document.querySelector('#pdf-template-fields');
  const saveNfpaDraftButton = document.querySelector('#save-nfpa-draft');
  const downloadNfpaDraftButton = document.querySelector('#download-nfpa-draft');
  const nfpaDraftMessage = document.querySelector('#nfpa-draft-message');

  const form = document.querySelector('#inspection-form');
  const previewButton = document.querySelector('#preview-list');
  const modal = document.querySelector('#preview-modal');
  const body = document.querySelector('#preview-body');
  const summary = document.querySelector('#preview-summary');
  const message = document.querySelector('#message');
  const decisionField = document.querySelector('#point-decisions');
  const saveButtons = [...document.querySelectorAll('.save-review-action')];
  const deleteButtons = [...document.querySelectorAll('.delete-review-action')];
  const lists = document.querySelector('#point-lists');
  const listSelector = document.querySelector('#preview-list-selector');
  const closePreviewButton = document.querySelector('#close-preview');
  const deleteInspectionModal = document.querySelector('#delete-inspection-modal');
  const deleteInspectionSelector = document.querySelector('#delete-inspection-selector');
  const closeDeleteInspectionButton = document.querySelector('#close-delete-inspection');
  const cancelDeleteInspectionButton = document.querySelector('#cancel-delete-inspection');
  const confirmDeleteInspectionButton = document.querySelector('#confirm-delete-inspection');

  if (!form || !previewButton || !modal || !body || !homeScreen || !createScreen || !inspectionScreen) {
    return;
  }

  let previewLists = [];
  let selectedListIndex = 0;
  let renderedListIndex = null;
  let previewInputSignature = null;
  let currentInspectionId = null;
  let panelLocation = {};
  function panelDisplayName(panel) {
    return [panel.category || 'Panel', panelLocation.store_number || 'Store number not set', panelLocation.city || 'City not set'].join(' - ');
  }
  window.panelDisplayName = panelDisplayName;
  const nfpaDisplayName = form => form.panel_number ? panelDisplayName(form) : `${form.name}${form.category ? ' — ' + form.category : ''}`;
  function refreshPanelLabels(inspection) {
    panelLocation = {store_number: inspection.store_number, city: inspection.city};
    panelsRoot.querySelectorAll('details[data-panel-index] > summary').forEach(summary => {
      const panel = savedPanels[Number(summary.parentElement.dataset.panelIndex)];
      if (panel) summary.textContent = panelDisplayName(panel);
    });
    nfpaSections.querySelectorAll('details > summary').forEach(summary => {
      const form = nfpaForms.find(form => form.id === summary.parentElement.dataset.nfpaFormId);
      if (form) summary.textContent = nfpaDisplayName(form);
    });
    for (const option of nfpaSelect.options) {
      const form = nfpaForms.find(form => form.id === option.value);
      if (form) option.textContent = nfpaDisplayName(form);
    }
    for (const option of inspectionPointListSelector.options) {
      const panel = displayedPointLists.find(item => item.id === option.value);
      if (panel) option.textContent = panelDisplayName(panel);
    }
    document.querySelectorAll('[data-panel-display-category]').forEach(node => {node.textContent = panelDisplayName({category: node.dataset.panelDisplayCategory});});
  }
  let selectedNfpaForm = '';
  window.selectedNfpaForm = () => selectedNfpaForm;
  const checklistUrl = id => `/api/inspections/${id}/checklist${selectedNfpaForm ? "?nfpa_form_id="+encodeURIComponent(selectedNfpaForm) : ""}`;
  let nfpaForms = [];
  const nfpaSelect = document.getElementById('nfpa-form-selector');
  const nfpaSections = document.getElementById('nfpa-form-sections');
  const nfpaEditor = document.getElementById('nfpa-form-editor');
  let nfpaExpanded = true, nfpaFormsInspection = null, nfpaSwitching = false;
  function renderNfpaSections() {
    // Reuse the editor so unsaved controls and event handlers survive collapsing.
    nfpaEditor.remove(); nfpaSections.replaceChildren();
    document.getElementById('nfpa-empty-message').hidden = nfpaForms.length > 0;
    nfpaEditor.hidden = !nfpaForms.length;
    for (const form of nfpaForms) {
      const section = document.createElement('details'); section.dataset.nfpaFormId = form.id;
      const summary = document.createElement('summary');
      summary.textContent = nfpaDisplayName(form);
      section.append(summary);
      if (form.id === selectedNfpaForm) {section.open = nfpaExpanded; section.append(nfpaEditor);}
      summary.addEventListener('click', async event => {
        event.preventDefault();
        if (nfpaSwitching) return;
        if (form.id === selectedNfpaForm) {nfpaExpanded = !section.open; section.open = nfpaExpanded; return;}
        nfpaSwitching = true; nfpaEditor.disabled = true;
        try {
          await Promise.all([...checklistSaves]);
          if (hasDraft(nfpaEditor) || window.PdfIntegrations?.hasPendingFormSaves?.()) {checklistMessage.textContent = 'Save current edits before changing NFPA 72 sections.'; return;}
          document.getElementById('nfpa72-fields').replaceChildren();
          selectedNfpaForm = form.id; nfpaSelect.value = form.id; nfpaExpanded = true; mutationVersion++;
          document.dispatchEvent(new Event('nfpa-form-changed'));
          liveSnapshots.delete(checklistUrl(currentInspectionId));
          await loadInspectionChecklist(currentInspectionId);
          renderNfpaSections();
        } finally {nfpaSwitching = false; nfpaEditor.disabled = false;}
      });
      nfpaSections.append(section);
    }
    if (!nfpaForms.length) nfpaSections.after(nfpaEditor);
  }
  async function loadNfpaForms() {
    const id = currentInspectionId;
    if (!id) return;
    const response = await fetch(`/api/inspections/${id}/nfpa-forms`);
    if (!response.ok || currentInspectionId !== id) return;
    const result = await response.json();
    const forms = result.forms.filter(form => form.visible !== false).sort((a, b) => (a.panel_number ?? Infinity) - (b.panel_number ?? Infinity));
    if (nfpaFormsInspection === id && JSON.stringify(nfpaForms) === JSON.stringify(forms)) return;
    if (nfpaFormsInspection === id && (hasDraft(nfpaEditor) || nfpaEditor.contains(document.activeElement) || checklistSaves.size || nfpaSwitching)) return;
    const previous = selectedNfpaForm;
    if (nfpaFormsInspection !== id) nfpaExpanded = true;
    nfpaFormsInspection = id; nfpaForms = forms;
    nfpaSelect.replaceChildren(...forms.map(f => new Option(nfpaDisplayName(f), f.id)));
    if (!forms.some(form => form.id === selectedNfpaForm)) {selectedNfpaForm = forms[0]?.id || ''; nfpaExpanded = true;}
    nfpaSelect.value = selectedNfpaForm;
    renderNfpaSections();
    if (previous !== selectedNfpaForm) {
      document.getElementById('nfpa72-fields').replaceChildren();
      nfpaEditor.disabled = true;
      mutationVersion++;
      document.dispatchEvent(new Event('nfpa-form-changed'));
      liveSnapshots.delete(checklistUrl(id));
      try { await loadInspectionChecklist(id); } finally {nfpaEditor.disabled = false;}
    }
  }
  let inspectionPoints = [];
  let pendingEventDates = new Map();
  let showMissingOnly = false;
  let currentPointListId = null;
  let inspectionOptions = [];
  let suppressInspectionDetailsSave = false;
  let inspectionDetailsSaveQueue = Promise.resolve();
  let currentUser = null;
  const phoneLayout = window.matchMedia('(max-width: 767px), (pointer: coarse) and (max-height: 540px)');
  const canAdminister = () => currentUser?.is_admin && currentUser.admin_available
    && !currentUser.force_password_reset && navigator.onLine && !phoneLayout.matches;
  let expiredView = null;
  let adminTaskActor = null;
  let tableEditable = false;
  let activePdfTemplateKey = 'nfpa72';
  let activePdfTemplateFields = {};
  let activePdfTemplateFieldNames = [];

  // Poll shared server state; local drafts remain private until their existing Save action.
  let currentScreen = 'login';
  let viewVersion = 0;
  let mutationVersion = 0;
  let pendingWrites = 0;
  let loadingInspection = 0;
  let navigationId = 0;
  let syncing = false;
  const liveSnapshots = new Map();
  const fieldBaselines = new WeakMap();
  const controlValue = (control) => control.type === 'checkbox' ? control.checked : control.value;
  const rememberControls = (root) => root?.querySelectorAll('input,select,textarea').forEach((control) => fieldBaselines.set(control, controlValue(control)));
  if (window.PdfIntegrations) window.PdfIntegrations.hasLegacyDrafts = () => checklistSaves.size > 0 || hasDraft(document.querySelector('#store-data-section')) || hasDraft(checklistContainer) || hasDraft(panelsRoot) || hasDraft(acceptedPointsBody);
  const hasDraft = (root) => Boolean(root?.querySelector('[data-checklist-dirty="true"]')) || [...(root?.querySelectorAll('input,select,textarea') || [])].some((control) => control.id !== "nfpa-form-selector" && fieldBaselines.has(control) && fieldBaselines.get(control) !== controlValue(control));
  const rememberResponse = (url, value) => liveSnapshots.set(url, JSON.stringify(value));
  const fetch = async (url, options = {}) => {
    const write = !['GET', 'HEAD'].includes((options.method || 'GET').toUpperCase());
    if (write) { pendingWrites++; mutationVersion++; }
    try { return await window.fetch(url, options); }
    finally { if (write) { pendingWrites--; mutationVersion++; liveSnapshots.clear(); } }
  };
  document.addEventListener('input', () => { mutationVersion++; });
  document.addEventListener('change', () => { mutationVersion++; });
  const detailFieldIds = {
    store_number: 'inspection-store-number',
    store_type: 'inspection-store-type',
    address: 'inspection-address',
    city: 'inspection-city',
    state: 'inspection-state',
    manager_name: 'inspection-manager-name',
    store_phone_number: 'inspection-store-phone-number',
    inspector_name: 'inspection-inspector',
    start_date: 'inspection-start-date',
    completion_date: 'inspection-end-date',
    due_date: 'inspection-due-date',
  };
  const detailFields = () => Object.fromEntries(Object.entries(detailFieldIds)
    .map(([key, id]) => [key, document.getElementById(id)]));

  const panelsRoot = document.querySelector('#inspection-panels');
  const panelCount = document.querySelector('#inspection-panel-count');
  const panelMessage = document.querySelector('#panel-message');
  let savedPanels = [], availablePanelTypes = [], uploadPanelTarget = null;
  let panelSaveQueue = Promise.resolve(), panelSaving = 0;
  const blankPanel = () => ({category:'', manufacturer:'', model:'', firmware:'', point_list_id:null, nfpa72:false, nfpa_form_id:null});
  const copyPanels = panels => panels.map(panel => ({...panel}));

  function fillPanelTypeOptions(select, value) {
    select.replaceChildren(new Option('Choose Type', ''));
    for (const item of availablePanelTypes) select.add(new Option(item.name, item.name));
    if (value && !availablePanelTypes.some(item => item.name === value)) select.add(new Option(value, value));
    select.value = value;
  }

  function updatePanelActions() {
    panelCount.disabled = panelSaving > 0;
    for (const checkbox of panelsRoot.querySelectorAll('input[data-panel-field="nfpa72"]')) {
      checkbox.disabled = panelSaving > 0 || !savedPanels[Number(checkbox.dataset.panelIndex)]?.category;
      checkbox.title = !savedPanels[Number(checkbox.dataset.panelIndex)]?.category ? 'Select a Type first.' : '';
    }
    for (const button of panelsRoot.querySelectorAll('[data-upload-panel]')) {
      const panel = savedPanels[Number(button.dataset.uploadPanel)];
      button.disabled = panelSaving > 0 || !panel?.category || hasDraft(panelsRoot);
    }
  }

  function renderPanels(panels, force = false) {
    if (!force && (panelSaving || hasDraft(panelsRoot) || panelsRoot.contains(document.activeElement))) return;
    if (!force && JSON.stringify(panels) === JSON.stringify(savedPanels)) return;
    const open = new Set([...panelsRoot.querySelectorAll('details[open]')].map(node => Number(node.dataset.panelIndex)));
    savedPanels = copyPanels(panels.length ? panels : [blankPanel()]);
    panelCount.replaceChildren(...[1,2,3,4].map(count => new Option(String(count), String(count))));
    if (savedPanels.length > 4) panelCount.add(new Option(`${savedPanels.length} existing panels`, String(savedPanels.length)));
    panelCount.value = String(savedPanels.length);
    panelsRoot.replaceChildren();
    savedPanels.forEach((panel, index) => {
      const details = document.createElement('details'); details.dataset.panelIndex = index; details.open = open.has(index) || index === 0;
      const summary = document.createElement('summary'); summary.textContent = panelDisplayName(panel);
      const fields = document.createElement('div'); fields.className = 'panel-equipment-fields inspection-details inspection-data-grid';
      for (const [key, label] of [['category','Type'],['manufacturer','Manufacturer'],['model','Model'],['firmware','Firmware']]) {
        const row = document.createElement('div'); row.className = 'form-field';
        const name = document.createElement('label'); name.htmlFor = `panel-${index + 1}-${key}`; name.textContent = label + ':';
        const control = document.createElement(key === 'category' ? 'select' : 'input');
        control.id = name.htmlFor; control.dataset.panelField = key; control.dataset.panelIndex = index;
        if (key === 'category') fillPanelTypeOptions(control, panel[key]);
        else { control.type = 'text'; control.maxLength = 120; control.value = panel[key]; }
        control.addEventListener('change', () => savePanelField(control));
        control.addEventListener('keydown', event => { if(event.key === 'Enter') {event.preventDefault(); control.blur();} });
        control.addEventListener('input', updatePanelActions);
        row.append(name, control); const compact = document.createElement('div'); compact.className = 'compact-field'; compact.append(row); fields.append(compact);
      }
      const status = document.createElement('p'); status.className = 'panel-points-status';
      const button = document.createElement('button'); button.type = 'button';
      if (panel.point_list_id) {
        status.textContent = 'Points List uploaded.';
        button.textContent = 'Open Points List';
        button.addEventListener('click', async () => {
          await panelSaveQueue;
          if (hasDraft(panelsRoot)) { panelMessage.textContent = 'Save or reload panel edits before opening the Points List.'; return; }
          await openInspection(currentInspectionId, panel.point_list_id);
          activateInspectionTab('points-events-section');
        });
      } else {
        status.textContent = 'No Points List uploaded.';
        button.textContent = 'Upload Points List'; button.dataset.uploadPanel = index;
        button.addEventListener('click', () => beginPanelUpload(index));
      }
      const nfpaLabel = document.createElement('label'); nfpaLabel.className = 'panel-nfpa-choice';
      const nfpa = document.createElement('input'); nfpa.type = 'checkbox'; nfpa.id = `panel-${index + 1}-nfpa72`; nfpa.dataset.panelField = 'nfpa72'; nfpa.dataset.panelIndex = index; nfpa.checked = panel.nfpa72;
      nfpa.addEventListener('change', () => savePanelField(nfpa));
      nfpaLabel.append(nfpa, document.createTextNode('Add NFPA 72'));
      details.append(summary, fields, nfpaLabel, status, button); panelsRoot.append(details);
    });
    rememberControls(panelsRoot);
    updatePanelActions();
  }

  function queuePanelSave(makeAfter, onSaved = () => {}) {
    const inspectionId = currentInspectionId;
    panelSaving++; updatePanelActions();
    panelSaveQueue = panelSaveQueue.catch(() => {}).then(async () => {
      if (inspectionId !== currentInspectionId) return;
      const before = copyPanels(savedPanels), after = makeAfter(before);
      if (JSON.stringify(after) === JSON.stringify(before)) return;
      panelMessage.textContent = 'Saving panels…';
      try {
        const response = await fetch(`/api/inspections/${inspectionId}/panels`, {method:'PUT', headers:{'Content-Type':'application/json'}, body:JSON.stringify({panels:after, expected_panels:before})});
        const result = await response.json();
        if (!response.ok) throw new Error(taskError(result, 'Unable to save panels.'));
        if (currentInspectionId !== inspectionId) return;
        savedPanels = copyPanels(result.panels);
        await onSaved(result.panels);
        await loadNfpaForms();
        panelMessage.textContent = 'Panels saved.';
      } catch (error) {
        if (currentInspectionId === inspectionId) panelMessage.textContent = error.message;
      } finally {
        if (currentInspectionId === inspectionId) panelCount.value = String(savedPanels.length);
      }
    }).finally(() => { panelSaving--; updatePanelActions(); });
    return panelSaveQueue;
  }

  function savePanelField(control) {
    const index = Number(control.dataset.panelIndex), key = control.dataset.panelField, value = controlValue(control);
    return queuePanelSave(before => before.map((panel, i) => i === index ? {...panel, [key]:value} : panel), panels => {
      if (control.isConnected && controlValue(control) === value) {if (control.type === 'checkbox') control.checked = panels[index][key]; else control.value = panels[index][key]; fieldBaselines.set(control, controlValue(control));}
      const summary = panelsRoot.querySelector(`details[data-panel-index="${index}"] summary`);
      if (summary) summary.textContent = panelDisplayName(panels[index]);
    });
  }

  panelCount.addEventListener('change', async () => {
    const count = Number(panelCount.value);
    if (hasDraft(panelsRoot)) {panelCount.value = String(savedPanels.length); panelMessage.textContent = 'Save or reload panel edits before changing the number of panels.'; return;}
    await queuePanelSave(before => Array.from({length:count}, (_, i) => before[i] || blankPanel()), panels => renderPanels(panels, true));
  });
  document.querySelector('#reload-panels').addEventListener('click', async () => {
    await panelSaveQueue;
    if (hasDraft(panelsRoot) && !window.confirm('Discard unsaved panel edits and reload saved values?')) return;
    const id = currentInspectionId;
    try {
      const response = await fetch(`/api/inspections/${id}`); const result = await response.json();
      if (!response.ok || result.error) throw new Error(result.error || 'Unable to reload panels.');
      if (id === currentInspectionId) {renderPanels(result.panels, true); panelMessage.textContent = 'Panels reloaded.';}
    } catch(error) { panelMessage.textContent = error.message; }
  });
  document.querySelector('#configure-panels').addEventListener('click', () => activateInspectionTab('panel-section', true));
  async function beginPanelUpload(index) {
    await panelSaveQueue;
    const panel = savedPanels[index];
    if (!panel?.category || panel.point_list_id || hasDraft(panelsRoot)) return;
    resetCreateForm();
    try { await loadPanelTypes(); } catch(error) {panelMessage.textContent = error.message; return;}
    uploadPanelTarget = {inspectionId:currentInspectionId, number:index + 1, category:panel.category};
    const select = lists.querySelector('select'); select.value = panel.category; select.disabled = true;
    document.querySelector('#create-screen h2').textContent = `${panelDisplayName(panel)} — Upload Points List`;
    message.textContent = '';
    showScreen('create');
  }

  async function refreshSharedState() {
    if (syncing || !currentUser || currentScreen === 'login' || document.hidden || pendingWrites || loadingInspection) return;
    syncing = true;
    const version = mutationVersion;
    const view = viewVersion;
    const inspectionId = currentInspectionId;
    const listId = currentPointListId;
    const valid = () => version === mutationVersion && view === viewVersion && !pendingWrites && !loadingInspection
      && inspectionId === currentInspectionId && listId === currentPointListId;
    const read = async (url) => {
      const response = await fetch(url, { cache: 'no-store', signal: AbortSignal.timeout(10000) });
      if (response.status === 401) throw new Error('Session expired. Sign in again.');
      if (!response.ok) throw new Error('Connection interrupted. Retrying automatically.');
      const result = await response.json();
      if (!valid()) return null;
      return result;
    };
    const collection = async (url, root, reload, protectFocus = true) => {
      const result = await read(url);
      if (result && liveSnapshots.get(url) !== JSON.stringify(result) && (!protectFocus || !hasDraft(root)) && (!protectFocus || !root?.contains(document.activeElement))) await reload(result);
    };
    try {
      const session = await read('/api/auth/me');
      if (!session) return;
      if (!session.authenticated || session.user.force_password_reset) {
        expiredView = {screen: currentScreen, userId: currentUser?.id};
        currentUser = session.user || null; updateUserChrome();
        document.querySelectorAll('.modal.open').forEach((item) => item.classList.remove('open'));
        showScreen('login');
        passwordResetForm.classList.toggle('hidden', !session.authenticated);
        loginForm.classList.toggle('hidden', Boolean(session.authenticated));
        loginMessage.textContent = session.authenticated ? 'Password reset is required before continuing.' : 'Session expired. Sign in again.';
        return;
      }
      currentUser = session.user; updateUserChrome();
      if (currentScreen === 'home') await collection('/api/inspections', homeScreen, loadInspections, false);
      if (!valid()) return;
      await collection('/api/point-lists/types', lists, loadPanelTypes);
      if (!valid()) return;
      if (currentScreen === 'admin') {
        const tab = adminTabs.find((item) => item.getAttribute('aria-selected') === 'true')?.id;
        if (tab === 'admin-tab-users') {
          if (!adminUsersBody.querySelector('.editing')) await collection('/api/admin/users', adminUsersBody, loadAdminUsers);
          if (valid()) await collection('/api/admin/settings', document.querySelector('.settings-row'), loadAdminSettings);
        } else if (tab === 'admin-tab-panel-types') {
          // Shared panel types were refreshed above.
        } else if (tab === 'admin-tab-integrations') {
          await window.PdfIntegrations?.refreshAdmin();
        } else if (['admin-tab-store-data','admin-tab-nfpa72','admin-tab-compliance'].includes(tab)) await collection('/api/admin/inspection-tasks', inspectionTasksBody, loadAdminInspectionTasks);
      }
      if (currentScreen === 'inspection' && inspectionId && valid()) {
        const url = `/api/inspections/${inspectionId}${listId ? `?point_list_id=${encodeURIComponent(listId)}` : ''}`;
        const response = await fetch(url, { cache: 'no-store', signal: AbortSignal.timeout(10000) });
        const result = await response.json();
        if (!valid()) return;
        if (response.status === 404 && result.detail === 'Points List not found.') {
          await openInspection(inspectionId);
          inspectionMessage.textContent = 'The selected Points List was deleted on another device.';
          return;
        }
        if (response.status === 404 || result.error === 'inspection not found') {
          currentInspectionId = null; currentPointListId = null;
          showScreen('home'); await loadInspections();
          homeMessage.textContent = 'This inspection was deleted on another device.';
          return;
        }
        if (!response.ok || result.error) throw new Error('Connection interrupted. Retrying automatically.');
        refreshPanelLabels(result);
        inspectionName.textContent = result.name;
        if (pendingReasonsSave?.id !== inspectionId) {
          savedInspectionReasons = result.reasons;
          renderInspectionReasons(savedInspectionReasons);
        }
        if (pendingStatusSave?.id !== inspectionId && document.activeElement !== inspectionStatus) {
          savedInspectionStatus = result.workflow_status;
          inspectionStatus.value = savedInspectionStatus;
          fieldBaselines.set(inspectionStatus, savedInspectionStatus);
        }
        for (const [key, control] of Object.entries(detailFields())) {
          const value = String(result[key] ?? '');
          if (control !== document.activeElement && (!fieldBaselines.has(control) || control.value === fieldBaselines.get(control))) {
            setNativeValue(control, value);
            fieldBaselines.set(control, value);
          }
        }
        renderPanels(result.panels || []);
        const pointLists = result.point_lists || [];
        if (!listId && result.selected_point_list_id) {
          await openInspection(inspectionId, result.selected_point_list_id); return;
        }
        if (listId && !pointLists.some((item) => item.id === listId)) {
          await openInspection(inspectionId);
          inspectionMessage.textContent = 'The selected Points List was deleted on another device.'; return;
        }
        const listSnapshot = JSON.stringify(pointLists);
        if (liveSnapshots.get('inspection-point-lists') !== listSnapshot && document.activeElement !== inspectionPointListSelector) {
          renderInspectionPointListSelector(pointLists, listId);
          liveSnapshots.set('inspection-point-lists', listSnapshot);
        }
        const uploads = result.event_history_files || [];
        if (uploads.length && liveSnapshots.get('event-history-files') !== JSON.stringify(uploads)) {
          inspectionMessage.textContent = `Event History uploads: ${uploads.join(', ')}`;
        }
        rememberResponse('event-history-files', uploads);
        const points = result.accepted_points || [];
        pendingEventDates = new Map(points.filter((point) => point.pending_event_date && !point.event_date).map((point) => [Number(point.address), point.pending_event_date]));
        syncEventResultActions();
        if (tableEditable) {
          // Merge untouched fields while preserving each local table edit.
          for (const point of inspectionPoints) {
            const remote = points.find((item) => item.id === point.id);
            if (!remote || point.highlightSaving) continue;
            point.event_date = remote.event_date || '';
            point.device_highlighted = remote.device_highlighted;
            point.device_event_missing = remote.device_event_missing;
            const cell = [...acceptedPointsBody.querySelectorAll('.device-type-cell')].find((item) => item.dataset.pointId === point.id);
            if (cell) {
              updateDeviceCellStatus(cell, point);
              updateAcceptedTimeCell(cell.parentElement.querySelector('.accepted-time-cell'), point);
            }
            const fields = [['text', 'editableText'], ['address', 'editableAddress'], ['location', 'location'], ['event_date', 'editableEventDate']];
            fields.forEach(([key, localKey], index) => {
              const control = cell?.parentElement.cells[index + 1]?.querySelector('input');
              if (control === document.activeElement) return;
              if (String(point[localKey] ?? '') !== String(point.serverValues?.[key] ?? '')) return;
              point[localKey] = remote[key] ?? '';
              if (control) control.value = key === 'event_date' && !remote[key] && remote.pending_event_date ? `${remote.pending_event_date} (pending)` : String(remote[key] ?? '');
              point.serverValues[key] = remote[key];
            });
          }
          if (JSON.stringify(inspectionPoints.map((point) => point.id)) !== JSON.stringify(points.map((point) => point.id))) {
            const active = document.activeElement;
            const activeCell = active?.closest('.device-type-cell') || active?.closest('tr')?.querySelector('.device-type-cell');
            const activeId = activeCell?.dataset.pointId;
            const column = active?.closest('td')?.cellIndex;
            const selection = active?.selectionStart;
            const previous = new Map(inspectionPoints.map((point) => [point.id, point]));
            inspectionPoints = points.map((point) => previous.get(point.id) || {
              ...point, serverValues: { ...point }, editableText: point.text ?? '',
              editableAddress: point.address ?? '', editableEventDate: point.event_date ?? '', location: point.location ?? '',
            });
            renderVisibleAcceptedPoints();
            const cell = [...acceptedPointsBody.querySelectorAll('.device-type-cell')].find((item) => item.dataset.pointId === activeId);
            const control = cell?.parentElement.cells[column]?.querySelector('input');
            if (control) { control.focus({ preventScroll: true }); if (selection !== null && selection !== undefined) control.setSelectionRange(selection, selection); }
          }
        } else if (!inspectionPoints.some((point) => point.highlightSaving) && liveSnapshots.get('accepted-points') !== JSON.stringify(points)) {
          renderAcceptedPoints(points);
        }
        if (valid() && document.activeElement !== nfpaSelect) await loadNfpaForms();
        if (valid()) void window.PdfIntegrations?.refreshDetails?.();
        if (valid() && !checklistSaves.size && !hasDraft(checklistContainer)) await collection(checklistUrl(inspectionId), checklistContainer, (result) => loadInspectionChecklist(inspectionId, result), false);
      }
      if (valid() && nfpaDraftModal?.classList.contains('open')) {
        const key = activePdfTemplateKey;
        const result = await read(`/api/inspections/${inspectionId}/pdf-templates/${encodeURIComponent(key)}?nfpa_form_id=${encodeURIComponent(selectedNfpaForm)}`);
        if (result && key === activePdfTemplateKey) {
          let changed = false;
          for (const control of pdfTemplateFieldsContainer.querySelectorAll('input')) {
            if (control === document.activeElement || control.value !== fieldBaselines.get(control)) continue;
            const name = control.id.slice('pdf-field-'.length);
            const value = String(result.fields?.[name] ?? '');
            if (control.value !== value) changed = true;
            control.value = value; fieldBaselines.set(control, value); activePdfTemplateFields[name] = value;
          }
          if (changed) refreshPdfTemplatePreviewFrame();
        }
      }
      if (valid() && document.querySelector('#live-sync-status').textContent !== 'Live updates on') document.querySelector('#live-sync-status').textContent = 'Live updates on';
    } catch (error) {
      if (valid()) document.querySelector('#live-sync-status').textContent = 'Connection interrupted. Retrying automatically.';
    } finally { syncing = false; }
  }
  window.setInterval(refreshSharedState, 3000);
  document.addEventListener('visibilitychange', () => { if (!document.hidden) refreshSharedState(); });
  window.addEventListener('online', () => { updateAdminAccess(); refreshSharedState(); });
  window.addEventListener('offline', updateAdminAccess);
  phoneLayout.addEventListener('change', updateAdminAccess);

  function updateAdminAccess() {
    const available = Boolean(canAdminister());
    adminMenuOption.classList.toggle('hidden', !available);
    document.querySelector('#rename-inspection').classList.toggle('hidden', !available);
    if (available) return;
    if (renameDialog.open) renameDialog.close();
    if (currentScreen === 'admin') {
      closeAdminAddUserModal();
      document.querySelectorAll('dialog.field-help-dialog[open]').forEach(dialog => dialog.close());
      showScreen('home');
    }
  }

  function showScreen(name) {
    if (name === 'admin' && !canAdminister()) name = 'home';
    if (name !== 'admin' && resetDialog.open) resetDialog.close();
    reasonsMenu.open = false;
    if (homeMenuWrap) homeMenuWrap.open = false;
    currentScreen = name; viewVersion++; navigationId++;
    window.PdfIntegrations?.setInspection?.(name === 'inspection' ? currentInspectionId : null);
    loginScreen?.classList.toggle('hidden', name !== 'login');
    homeScreen.classList.toggle('hidden', name !== 'home');
    createScreen.classList.toggle('hidden', name !== 'create');
    inspectionScreen.classList.toggle('hidden', name !== 'inspection');
    adminScreen?.classList.toggle('hidden', name !== 'admin');
  }

  function clearPreviewState() {
    previewLists = [];
    selectedListIndex = 0;
    renderedListIndex = null;
    previewInputSignature = null;
    decisionField.value = '[]';
  }

  function resetCreateForm() {
    form.reset();
    clearPreviewState();
    message.textContent = '';
  }

  function formatInspectionLabel(inspection) {
    return inspection.name;
  }

  function updateUserChrome() {
    updateAdminAccess();
    if (adminTaskActor !== (currentUser?.id || null)) {
      adminUsersBody.replaceChildren();
      // Private definition edits must not survive an account/session change.
      inspectionTasksBody.querySelectorAll('tbody').forEach(body => body.replaceChildren());
      adminTaskSnapshot = [];
      showInactiveTasks.checked = false;
      inspectionTasksMessage.textContent = '';
      adminTaskActor = currentUser?.id || null;
    }
    window.PdfIntegrations?.setActor?.(currentUser?.id || null);
    if (!currentUser) {
      userBar?.classList.add('hidden');
      if (activeUserLabel) {
        activeUserLabel.textContent = '';
      }
      return;
    }
    userBar?.classList.remove('hidden');
    if (activeUserLabel) {
      activeUserLabel.textContent = `${currentUser.username || currentUser.email}${currentUser.is_admin ? ' (Admin)' : ''}`;
    }
    if (avatarButton) {
      const id = (currentUser.username || currentUser.email || '').slice(0, 2).replace(/[^a-zA-Z]/g, '').toUpperCase();
      avatarButton.textContent = id || 'U';
    }
  }

  function taskError(result, fallback) {
    if (Array.isArray(result.detail)) return result.detail.map((item) => item.msg).join(' ');
    return result.error || result.detail || fallback;
  }

  function makeTaskTypeSelect(value) {
    const select = document.createElement('select');
    select.className = 'admin-task-type'; select.setAttribute('aria-label', 'Task type');
    for (const [key, label] of [['checkbox', 'Checkbox (Yes / No / NA)'], ['textbox', 'Textbox'], ['dropdown', 'Dropdown']]) select.add(new Option(label, key));
    select.value = value || 'checkbox';
    return select;
  }

  const normalizeChoice = value => value.trim().replace(/\s+/g, ' ');
  let choiceEditorId = 0;
  function createTaskOptionsEditor(root, typeSelect, options, toggle, maxLength = 120) {
    root.classList.add('task-options-editor');
    root.id = `task-choices-${++choiceEditorId}`;
    root.append(document.querySelector('#choice-editor-header').content.cloneNode(true));
    const rows = root.querySelector('.choice-list');
    const add = root.querySelector('.add-task-choice');
    const undo = root.querySelector('.undo-choice');
    const feedback = root.querySelector('.choice-feedback');
    const removed = [];
    const inputs = () => [...rows.querySelectorAll('.task-option-input')];
    const dropdown = () => typeSelect.value === 'dropdown';
    function expand(open) {
      root.classList.toggle('hidden', !open);
      toggle.setAttribute('aria-expanded', String(open));
    }
    toggle.setAttribute('aria-controls', root.id);
    toggle.addEventListener('click', () => expand(toggle.getAttribute('aria-expanded') !== 'true'));

    function validate() {
      const seen = new Set();
      let error = '';
      for (const input of inputs()) {
        const value = normalizeChoice(input.value).toLowerCase();
        const message = !value ? 'Enter a choice or remove the empty row.' : seen.has(value) ? 'Each choice must be unique.' : '';
        input.setCustomValidity(message);
        if (value || input.hasAttribute('aria-invalid')) input.setAttribute('aria-invalid', String(Boolean(message)));
        if (message && input.getAttribute('aria-invalid') === 'true') error ||= message;
        seen.add(value);
      }
      feedback.textContent = error;
    }

    function refreshOrder() {
      const count = rows.childElementCount;
      toggle.querySelector('span').textContent = `${count} ${count === 1 ? 'choice' : 'choices'}`;
      root.querySelector('.choice-count').textContent = `${count} / 50`;
      add.disabled = undo.disabled = count >= 50;
      undo.hidden = !removed.length;
      [...rows.children].forEach((row, index) => {
        row.querySelector('.choice-number').textContent = index + 1;
        row.querySelector('.task-option-input').setAttribute('aria-label', `Dropdown choice ${index + 1}`);
        row.querySelector('.move-task-choice-up').disabled = index === 0;
        row.querySelector('.move-task-choice-down').disabled = index === count - 1;
        for (const [selector, action] of [['.move-task-choice-up','Move up'], ['.move-task-choice-down','Move down'], ['.remove-task-choice','Remove']]) {
          row.querySelector(selector).setAttribute('aria-label', `${action} choice ${index + 1}`);
        }
      });
    }
    function changed() {
      refreshOrder();
      root.dispatchEvent(new Event('input', {bubbles: true}));
    }
    root.addEventListener('input', () => {
      mutationVersion++;
      validate();
    });

    function append(value = '') {
      const row = document.querySelector('#choice-editor-item').content.firstElementChild.cloneNode(true);
      const input = row.querySelector('.task-option-input');
      input.maxLength = maxLength;
      input.value = value;
      for (const direction of ['up', 'down']) {
        const move = row.querySelector(`.move-task-choice-${direction}`);
        move.addEventListener('click', () => {
          const sibling = direction === 'up' ? row.previousElementSibling : row.nextElementSibling;
          if (!sibling) return;
          if (direction === 'up') rows.insertBefore(row, sibling);
          else rows.insertBefore(sibling, row);
          changed();
          (move.disabled ? input : move).focus();
        });
      }
      input.addEventListener('keydown', event => {
        if (event.isComposing) return;
        if (event.key === 'Enter') {
          event.preventDefault();
          if (!input.reportValidity()) return;
          if (row.nextElementSibling) row.nextElementSibling.querySelector('.task-option-input').focus();
          else add.click();
        } else if (event.altKey && ['ArrowUp','ArrowDown'].includes(event.key)) {
          event.preventDefault();
          row.querySelector(event.key === 'ArrowUp' ? '.move-task-choice-up' : '.move-task-choice-down').click();
          input.focus();
        }
      });
      row.querySelector('.remove-task-choice').addEventListener('click', () => {
        const next = row.nextElementSibling || row.previousElementSibling;
        removed.push({row, index: [...rows.children].indexOf(row)});
        row.remove();
        changed();
        (next?.querySelector('.task-option-input') || add).focus();
      });
      rows.append(row);
      return input;
    }
    add.addEventListener('click', () => {
      const input = append();
      changed();
      input.focus();
    });
    undo.addEventListener('click', () => {
      const {row, index} = removed.pop();
      rows.insertBefore(row, rows.children[index] || null);
      changed();
      row.querySelector('.task-option-input').focus();
    });
    for (const option of options) append(option);
    function refresh(open) {
      if (dropdown() && !rows.childElementCount) append();
      for (const input of inputs()) input.disabled = !dropdown();
      toggle.hidden = !dropdown();
      expand(dropdown() && open);
      refreshOrder();
      validate();
    }
    typeSelect.addEventListener('change', () => {
      refresh(true);
      if (dropdown()) inputs()[0].focus();
    });
    refresh(false);
    return {
      values: () => dropdown() ? inputs().map(input => normalizeChoice(input.value)) : [],
      valid: () => {
        if (!dropdown()) return true;
        if (!rows.childElementCount) add.click();
        const invalid = inputs().find(input => !input.validity.valid);
        if (!invalid) return true;
        expand(true);
        invalid.setAttribute('aria-invalid', 'true');
        validate();
        invalid.focus();
        return false;
      },
    };
  }
  const dataSections = [['store_data', 'Store Data'], ['nfpa72', 'NFPA 72'], ['compliance', 'Compliance']];
  const adminSectionBodies = new Map();
  let adminTaskSnapshot = [];
  let draggedTaskRow = null;
  const showInactiveTasks = document.querySelector('#show-inactive-tasks');

  function taskDefaultEditor(root, type, optionsRoot, initial = '', maxLength = 2000) {
    let current = initial;
    let defaultInput;
    const refresh = () => {
      const inputs = [...optionsRoot.querySelectorAll('.task-option-input')];
      const options = inputs.map(input => normalizeChoice(input.value));
      // Follow the selected row when a choice is renamed or reordered.
      const value = defaultInput ? options[inputs.indexOf(defaultInput)] || '' : root.firstElementChild?.value ?? current;
      const control = document.createElement(['textbox', 'date'].includes(type.value) ? 'input' : 'select');
      control.className = 'admin-task-default'; control.setAttribute('aria-label', 'Default value');
      if (['textbox', 'date'].includes(type.value)) { control.type = type.value === 'date' ? 'date' : 'text'; control.maxLength = maxLength; }
      else {
        control.add(new Option(type.value === 'checkbox' ? 'None' : 'No default', ''));
        for (const option of type.value === 'checkbox' ? ['Yes', 'No', 'NA'] : options.filter(Boolean)) control.add(new Option(option, option));
      }
      control.value = ['textbox', 'date'].includes(type.value) || [...control.options].some(option => option.value === value) ? value : '';
      if (type.value === 'dropdown') {
        const trackDefault = () => { defaultInput = control.value ? inputs[options.indexOf(control.value)] : null; };
        if (!defaultInput) trackDefault();
        control.addEventListener('change', trackDefault);
      }
      current = control.value; root.replaceChildren(control);
    };
    type.addEventListener('change', () => { current = ''; defaultInput = null; root.replaceChildren(); refresh(); });
    optionsRoot.addEventListener('input', refresh);
    refresh();
    return () => root.firstElementChild.value;
  }

  function applyInactiveVisibility() {
    for (const row of inspectionTasksBody.querySelectorAll('tr[data-task-id]')) row.hidden = row.dataset.active === 'false' && !showInactiveTasks.checked;
  }
  showInactiveTasks.addEventListener('change', applyInactiveVisibility);

  async function reorderTaskRow(row, target, after = false) {
    const body = row.parentElement;
    if (!row.dataset.taskId || target.parentElement !== body || !target.dataset.taskId || row === target) return;
    if (body.dataset.reordering) return;
    const previousRows = [...body.children];
    const section = body.dataset.section;
    const expected = adminTaskSnapshot.filter(task => task.section === section).map(task => task.id);
    body.insertBefore(row, after ? target.nextSibling : target);
    const ids = [...body.querySelectorAll('tr[data-task-id]')].map(item => item.dataset.taskId);
    if (JSON.stringify(ids) === JSON.stringify(expected)) return;
    body.dataset.reordering = 'true'; mutationVersion++;
    try {
      const response = await fetch('/api/admin/inspection-tasks/order', {
        method: 'PUT', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({section, task_ids: ids, expected_order: expected}),
      });
      const result = await response.json();
      if (!response.ok) throw new Error(taskError(result, 'Unable to save order.'));
      const ordered = new Map(ids.map((id, index) => [id, index + 1]));
      adminTaskSnapshot.filter(task => task.section === section).forEach(task => { task.position = ordered.get(task.id); });
      adminTaskSnapshot.sort((a, b) => a.position - b.position);
      inspectionTasksMessage.textContent = 'Task order saved.';
    } catch (error) {
      body.replaceChildren(...previousRows);
      inspectionTasksMessage.textContent = error.message;
    } finally { delete body.dataset.reordering; }
  }

  function makeAdminTaskRow(task, section) {
    const row = document.createElement('tr');
    if (task.id) row.dataset.taskId = task.id;
    else row.dataset.checklistDirty = 'true';
    row.dataset.active = String(task.active ?? true);
    const handleCell = document.createElement('td');
    const handle = document.createElement('button');
    handle.type = 'button'; handle.className = 'task-drag-handle secondary'; handle.textContent = '⠿';
    handle.draggable = Boolean(task.id); handle.disabled = !task.id;
    handle.setAttribute('aria-label', 'Reorder task'); handle.title = 'Drag to reorder; Alt + Up/Down also moves this task';
    handleCell.append(handle);
    row.addEventListener('dragstart', event => {
      if (event.target !== handle || !task.id) { event.preventDefault(); return; }
      draggedTaskRow = row; row.classList.add('task-dragging');
      event.dataTransfer.effectAllowed = 'move'; event.dataTransfer.setData('text/plain', task.id);
    });
    row.addEventListener('dragend', () => { draggedTaskRow = null; row.classList.remove('task-dragging'); });
    row.addEventListener('dragover', event => {
      if (draggedTaskRow?.parentElement === row.parentElement && task.id) { event.preventDefault(); event.dataTransfer.dropEffect = 'move'; }
    });
    row.addEventListener('drop', event => {
      event.preventDefault();
      if (draggedTaskRow) void reorderTaskRow(draggedTaskRow, row, event.clientY > row.getBoundingClientRect().top + row.offsetHeight / 2);
    });
    handle.addEventListener('keydown', event => {
      if (!event.altKey || !['ArrowUp', 'ArrowDown'].includes(event.key)) return;
      event.preventDefault();
      const rows = [...row.parentElement.querySelectorAll('tr[data-task-id]')].filter(item => !item.hidden);
      const index = rows.indexOf(row); const down = event.key === 'ArrowDown';
      const target = rows[index + (down ? 1 : -1)];
      if (target) void reorderTaskRow(row, target, down);
    });
    const textCell = document.createElement('td');
    const text = document.createElement('input');
    text.type = 'text'; text.value = task.text || ''; text.maxLength = 200; text.required = true;
    text.autocomplete = 'off'; text.className = 'admin-task-text'; text.setAttribute('aria-label', 'Task description');
    textCell.append(text);
    const typeCell = document.createElement('td');
    const type = makeTaskTypeSelect(task.input_type);
    type.querySelector('[value="checkbox"]').textContent = 'Checkbox';
    if (task.native_field) {
      if (task.allowed_input_types.includes('date')) type.add(new Option('Date', 'date'));
      for (const option of [...type.options]) {
        if (!task.allowed_input_types.includes(option.value)) option.remove();
      }
      type.value = task.input_type;
    }
    typeCell.append(type);
    const optionsRoot = document.createElement('div');
    const choicesCell = document.createElement('td');
    choicesCell.className = 'task-choices-cell';
    const toggle = document.createElement('button');
    toggle.type = 'button';
    toggle.className = 'toggle-task-choices';
    toggle.title = 'Edit dropdown choices';
    toggle.innerHTML = '<span></span><svg aria-hidden="true"><use href="#icon-chevron"/></svg>';
    choicesCell.append(toggle);
    const panel = document.createElement('td');
    panel.className = 'task-choice-panel';
    panel.colSpan = 7;
    panel.append(optionsRoot);
    const saveError = document.createElement('td');
    saveError.className = 'task-save-error';
    saveError.colSpan = 7;
    saveError.setAttribute('role', 'alert');
    const editor = createTaskOptionsEditor(optionsRoot, type, task.options || [], toggle, task.max_length);
    const defaultCell = document.createElement('td');
    const defaultValue = taskDefaultEditor(defaultCell, type, optionsRoot, task.default_value || '', task.max_length);
    const activeCell = document.createElement('td');
    const active = document.createElement('input');
    active.type = 'checkbox'; active.checked = task.active ?? true; active.className = 'admin-task-active'; active.setAttribute('aria-label', 'Task active');
    active.disabled = !task.id || Boolean(task.native_field);
    if (task.native_field) {
      const required = document.createElement('span');
      required.className = 'fixed-field-setting';
      required.textContent = 'Always';
      activeCell.append(required);
    } else {
      activeCell.append(active);
    }
    const actions = document.createElement('td'); actions.className = 'task-row-actions';
    const save = document.createElement('button');
    save.type = 'button'; save.className = 'save-data-task save-icon';
    save.innerHTML = '<svg aria-hidden="true"><use href="#icon-save"/></svg>';
    save.setAttribute('aria-label', 'Save task'); save.title = 'Save task';
    const remove = document.createElement('button');
    remove.type = 'button'; remove.className = 'secondary delete-data-task';
    remove.setAttribute('aria-label', 'Delete task'); remove.title = 'Delete task';
    remove.innerHTML = '<svg aria-hidden="true"><use href="#icon-trash"/></svg>';
    remove.hidden = Boolean(task.native_field);
    const snapshot = () => JSON.stringify([text.value, type.value, editor.values(), defaultValue(), active.checked]);
    const saved = snapshot();
    const syncSave = () => {
      const dirty = !task.id || saved !== snapshot();
      save.disabled = !dirty;
      row.classList.toggle('task-modified', dirty);
      if (dirty) optionsRoot.dataset.checklistDirty = 'true';
      else delete optionsRoot.dataset.checklistDirty;
    };
    row.addEventListener('input', syncSave);
    row.addEventListener('change', syncSave);
    row.addEventListener('keydown', event => {
      if (event.key === 'Enter' && !event.isComposing && event.target.matches('input[type="text"]')) {
        event.preventDefault();
        save.click();
      }
    });
    syncSave();
    save.addEventListener('click', async () => {
      saveError.textContent = '';
      if (!text.reportValidity() || !editor.valid()) return;
      row.inert = true;
      save.disabled = true; remove.disabled = true;
      try {
        const url = task.native_field ? `/api/admin/inspection-tasks/builtin/${task.native_field}` : '/api/admin/inspection-tasks' + (task.id ? `/${task.id}` : '');
        const payload = task.native_field ? {text: text.value, default_value: defaultValue()} : {text: text.value, section, input_type: type.value, options: editor.values(), default_value: defaultValue(), ...(task.id ? {active: active.checked} : {})};
        if (task.native_field && (type.value !== task.input_type || JSON.stringify(editor.values()) !== JSON.stringify(task.options))) {
          payload.input_type = type.value;
          payload.options = editor.values();
        }
        const response = await fetch(url, {
          method: task.id ? 'PATCH' : 'POST', headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify(payload),
        });
        const result = await response.json();
        if (!response.ok) throw new Error(taskError(result, 'Saving task failed.'));
        const replacement = makeAdminTaskRow(result.task, section);
        row.replaceWith(replacement); rememberControls(replacement);
        await loadAdminInspectionTasks(null, true);
        inspectionTasksMessage.textContent = task.id ? 'Task updated.' : 'Task added.';
      } catch (error) {
        saveError.textContent = error.message;
      }
      finally { row.inert = false; syncSave(); remove.disabled = false; }
    });
    remove.addEventListener('click', async () => {
      if (!task.id) { row.remove(); mutationVersion++; return; }
      if (!window.confirm('Delete this task from inspections? Existing answers and history will be retained.')) return;
      const wasDisabled = save.disabled;
      row.inert = true;
      save.disabled = true; remove.disabled = true;
      try {
        const response = await fetch(`/api/admin/inspection-tasks/${task.id}`, {
          method: 'PATCH', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({active: false}),
        });
        const result = await response.json();
        if (!response.ok) throw new Error(taskError(result, 'Deleting task failed.'));
        const replacement = makeAdminTaskRow(result.task, section);
        row.replaceWith(replacement); rememberControls(replacement);
        await loadAdminInspectionTasks(null, true);
        inspectionTasksMessage.textContent = 'Task deleted. Its history is retained.';
      } catch (error) { inspectionTasksMessage.textContent = error.message; }
      finally { row.inert = false; save.disabled = wasDisabled; remove.disabled = false; }
    });
    actions.append(save, remove);
    row.append(handleCell, textCell, typeCell, choicesCell, defaultCell, activeCell, actions, panel, saveError);
    return row;
  }

  for (const [section, label] of dataSections) {
    const details = document.createElement('details'); details.className = 'admin-data-section'; details.dataset.section = section; details.open = true;
    const summary = document.createElement('summary');
    const title = document.createElement('span'); title.textContent = label;
    const add = document.createElement('button'); add.type = 'button'; add.className = 'add-data-task'; add.textContent = 'Add Task'; add.setAttribute('aria-label', `Add ${label} task`);
    const scroll = document.createElement('div'); scroll.className = 'table-scroll';
    const table = document.createElement('table'); table.className = 'table';
    const head = document.createElement('thead');
    const header = document.createElement('tr');
    for (const title of ['', 'Label', 'Type', 'Choices', 'Default', 'Active', 'Actions']) { const th = document.createElement('th'); th.textContent = title; header.append(th); }
    head.append(header);
    const body = document.createElement('tbody'); body.dataset.section = section; adminSectionBodies.set(section, body);
    add.addEventListener('click', event => {
      event.preventDefault(); details.open = true;
      const row = makeAdminTaskRow({}, section); body.append(row); mutationVersion++;
      row.querySelector('.admin-task-text').focus();
    });
    summary.append(title, add); table.append(head, body); scroll.append(table); details.append(summary, scroll); inspectionTasksBody.append(details);
  }

  async function loadAdminInspectionTasks(supplied = null, preserve = false) {
    if (!supplied && !preserve && !hasDraft(inspectionTasksBody)) {
      for (const body of adminSectionBodies.values()) body.replaceChildren();
      inspectionTasksMessage.textContent = 'Loading inspection tasks...';
    }
    const response = supplied ? {ok: true} : await fetch('/api/admin/inspection-tasks');
    const result = supplied || await response.json();
    if (!response.ok) throw new Error(taskError(result, 'Unable to load inspection tasks.'));
    rememberResponse('/api/admin/inspection-tasks', result);
    adminTaskSnapshot = [...(result.builtin_fields || []), ...result.tasks].sort((a, b) => a.position - b.position);
    const existing = new Map([...inspectionTasksBody.querySelectorAll('tr[data-task-id]')].map(row => [row.dataset.taskId, row]));
    for (const task of adminTaskSnapshot) {
      const old = existing.get(task.id); existing.delete(task.id);
      // Refresh clean definitions without discarding another row's private edits.
      const row = old && (hasDraft(old) || old.contains(document.activeElement)) ? old : makeAdminTaskRow(task, task.section);
      if (row !== old) old?.remove();
      adminSectionBodies.get(task.section || 'compliance').append(row);
      if (row !== old) rememberControls(row);
    }
    for (const row of existing.values()) if (!hasDraft(row)) row.remove();
    // Uncommitted new tasks always stay at the bottom of their section.
    for (const body of adminSectionBodies.values()) for (const row of body.querySelectorAll('tr:not([data-task-id])')) body.append(row);
    applyInactiveVisibility();
    if (inspectionTasksMessage.textContent === 'Loading inspection tasks...') inspectionTasksMessage.textContent = '';
  }

  function updateChecklistProgress() {
    for (const [containerId, progressId] of [['store-data-fields','store-data-progress'],['compliance-fields','checklist-progress'],['nfpa72-fields','nfpa72-progress']]) {
      const controls = [...document.getElementById(containerId).querySelectorAll('[data-task-id]')];
      const complete = controls.filter(control => Boolean(control.value.trim())).length;
      document.getElementById(progressId).textContent = controls.length ? `${complete} of ${controls.length} complete` : '';
    }
  }

  function setNativeValue(control, value) {
    if (control.tagName === 'SELECT') {
      control.querySelector('[data-retired]')?.remove();
      if (value && ![...control.options].some(option => option.value === value)) {
        const previous = new Option(value + ' (previous choice)', value);
        previous.dataset.retired = 'true';
        control.add(previous);
      }
    }
    control.value = value;
    const group = control.nextElementSibling;
    if (group?.matches('[data-native-checkboxes]')) {
      const boxes = [...group.querySelectorAll('input')];
      for (const box of boxes) {
        box.checked = box.value === value;
        fieldBaselines.set(box, box.checked);
      }
      boxes[0].setCustomValidity(group.dataset.required && !boxes.some(box => box.checked) ? 'Choose Yes, No, or NA.' : '');
      group.querySelector('.task-value-note').textContent = value && !boxes.some(box => box.checked)
        ? 'Previous value: ' + value : '';
    }
  }

  function applyNativeFieldDefinitions(fields, creating = false) {
    for (const field of fields || []) {
      const key = field.native_field;
      const current = creating ? newInspectionForm.elements[key] : document.getElementById(detailFieldIds[key]);
      if (!current) continue;
      const label = current.parentElement.querySelector(`label[for="${current.id}"]`);
      label.textContent = field.text + ':';
      const kind = field.input_type;
      const choices = kind === 'checkbox' ? ['Yes', 'No', 'NA'] : field.options;
      const definition = JSON.stringify([kind, choices]);
      if (current.dataset.nativeDefinition === definition && !creating) continue;

      const oldGroup = current.nextElementSibling?.matches('[data-native-checkboxes]') ? current.nextElementSibling : null;
      const select = kind === 'dropdown';
      const checkbox = kind === 'checkbox';
      const replacement = document.createElement(select ? 'select' : 'input');
      replacement.id = current.id;
      replacement.name = current.name;
      replacement.className = current.className;
      replacement.required = current.required || Boolean(oldGroup?.dataset.required) || (creating && key === 'store_type');
      replacement.dataset.nativeDefinition = definition;
      if (select) {
        replacement.add(new Option('Select…', ''));
        for (const choice of choices) replacement.add(new Option(choice, choice));
      } else {
        replacement.type = checkbox ? 'hidden' : kind === 'date' ? 'date' : key === 'store_phone_number' ? 'tel' : 'text';
        if (kind === 'textbox') replacement.maxLength = field.max_length;
      }
      const focused = document.activeElement === current;
      const previous = current.value;
      if (!creating) {
        if (fieldBaselines.has(current)) fieldBaselines.set(replacement, fieldBaselines.get(current));
      }
      oldGroup?.remove();
      current.replaceWith(replacement);
      if (checkbox) {
        label.id = replacement.id + '-label';
        const group = document.createElement('div');
        group.className = 'task-checkbox-choices native-checkbox-choices';
        group.dataset.nativeCheckboxes = '';
        if (replacement.required) group.dataset.required = 'true';
        group.setAttribute('role', 'group');
        group.setAttribute('aria-labelledby', label.id);
        for (const choice of choices) {
          const box = document.createElement('input');
          box.type = 'checkbox';
          box.value = choice;
          const option = document.createElement('label');
          option.append(box, document.createTextNode(choice));
          group.append(option);
          box.addEventListener('change', () => {
            setNativeValue(replacement, box.checked ? choice : '');
            replacement.dispatchEvent(new Event('change', {bubbles: true}));
          });
        }
        const note = document.createElement('span');
        note.className = 'task-value-note';
        group.append(note);
        replacement.after(group);
      }
      setNativeValue(replacement, creating ? '' : previous);
      if (focused) (checkbox ? replacement.nextElementSibling.querySelector('input') : replacement).focus({preventScroll: true});
    }
  }

  async function loadInspectionChecklist(inspectionId, supplied = null) {
    const formId = selectedNfpaForm;
    await Promise.all([...checklistSaves]);
    if (currentInspectionId !== inspectionId || formId !== selectedNfpaForm) return;
    try {
      const response = supplied ? { ok: true } : await fetch(checklistUrl(inspectionId));
      const result = supplied || await response.json();
      if (currentInspectionId !== inspectionId || formId !== selectedNfpaForm) return;
      if (!response.ok) throw new Error(taskError(result, 'Unable to load Inspection fields.'));
      rememberResponse(checklistUrl(inspectionId), result);
      const focused = checklistContainer.contains(document.activeElement) ? document.activeElement : null;
      const focusedId = focused?.id;
      const selectionStart = focused?.selectionStart;
      const selectionEnd = focused?.selectionEnd;
      const fieldContainers = {store_data: document.getElementById('store-data-fields'), compliance: document.getElementById('compliance-fields'), nfpa72: document.getElementById('nfpa72-fields')};
      for (const container of Object.values(fieldContainers)) container.querySelectorAll(':scope > [data-custom-field]').forEach(row => row.remove());
      applyNativeFieldDefinitions(result.builtin_fields);
      for (const task of result.tasks) {
        if (task.panel_field) continue;
        const checkbox = task.input_type === 'checkbox';
        const row = document.createElement('div'); row.className = checkbox ? 'inspection-task-row' : 'form-field inspection-task-value';
        if (task.default_applied) row.title = 'Using the configured default. Saving an answer overrides it for this inspection.';
        const control = document.createElement(task.input_type === 'dropdown' ? 'select' : 'input');
        control.id = `checklist-task-${task.id}`; control.dataset.taskId = task.id;
        const label = document.createElement(checkbox ? 'span' : 'label');
        if (!checkbox) label.htmlFor = control.id;
        label.textContent = task.text + (checkbox ? '' : ':');
        label.style.margin = '0';
        const choices = [];
        const syncChoices = () => {
          for (const choice of choices) {
            choice.checked = choice.value === control.value;
            choice.disabled = control.disabled;
            fieldBaselines.set(choice, choice.checked);
          }
        };
        if (checkbox) {
          control.type = 'hidden'; control.value = task.value || '';
          label.id = `${control.id}-label`; label.className = 'inspection-task-description';
          const group = document.createElement('div'); group.className = 'task-checkbox-choices';
          group.setAttribute('role', 'group'); group.setAttribute('aria-labelledby', label.id);
          for (const value of ['Yes', 'No', 'NA']) {
            const choice = document.createElement('input'); choice.type = 'checkbox'; choice.value = value;
            choice.id = `${control.id}-${value.toLowerCase()}`;
            choice.dataset.checklistChoice = value;
            const option = document.createElement('label'); option.htmlFor = choice.id;
            option.append(choice, document.createTextNode(value)); group.append(option); choices.push(choice);
            choice.addEventListener('change', () => {
              if (control.disabled) return;
              control.value = choice.checked ? value : '';
              syncChoices(); updateChecklistProgress();
              control.dispatchEvent(new Event('change', { bubbles: true }));
            });
          }
          syncChoices(); row.append(label, control, group);
        }
        else {
          if (task.input_type === 'dropdown') {
            control.add(new Option('Select...', ''));
            for (const choice of task.options) control.add(new Option(choice, choice));
            if (task.removed_choice) control.add(new Option(`${task.value} (removed choice)`, task.value));
          } else { control.type = 'text'; control.maxLength = 2000; control.autocomplete = 'off'; }
          control.value = task.value || ''; row.append(label, control);
        }
        if (task.previous_type || task.removed_choice) {
          const note = document.createElement('span'); note.className = 'task-value-note';
          note.textContent = task.removed_choice ? 'Saved choice retained. Select a current choice to change it.' : 'The previous answer is retained in history. Enter a value for the new type.';
          row.append(note);
        }
        const compact = document.createElement('div'); compact.className = 'compact-field'; compact.dataset.customField = task.id; compact.append(row);
        fieldContainers[task.section || 'compliance'].append(compact);
        control.addEventListener('input', updateChecklistProgress);
        if (!checkbox) control.addEventListener('keydown', (event) => {
          if (event.key === 'Enter' && control.tagName === 'INPUT') { event.preventDefault(); control.dispatchEvent(new Event('change', { bubbles: true })); }
        });
        control.addEventListener('change', () => {
          if (control.disabled) return;
          const previous = fieldBaselines.get(control);
          const value = controlValue(control);
          if (value === previous) return;
          control.disabled = true;
          syncChoices();
          checklistMessage.textContent = 'Saving checklist value...';
          const save = (async () => {
            try {
              const response = await fetch(`/api/inspections/${inspectionId}/checklist/${task.id}${formId ? "?nfpa_form_id="+encodeURIComponent(formId) : ""}`, {
                method: 'PATCH', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ value, expected_revision: task.revision }),
              });
              const result = await response.json();
              if (!response.ok) throw new Error(taskError(result, 'Saving checklist value failed.'));
              task.revision = result.revision;
              fieldBaselines.set(control, value);
              if (currentInspectionId === inspectionId) checklistMessage.textContent = `${({store_data:'Store Data',nfpa72:'NFPA 72',compliance:'Compliance'})[task.section || 'compliance']} saved.`;
              return true;
            } catch (error) {
              // Keep the private answer on conflict or connection failure.
              if (currentInspectionId === inspectionId) checklistMessage.textContent = error.message;
              return false;
            } finally {
              control.disabled = false;
              syncChoices();
              if (currentInspectionId === inspectionId) updateChecklistProgress();
            }
          })();
          checklistSaves.add(save); save.finally(() => checklistSaves.delete(save));
        });
      }
      for (const container of Object.values(fieldContainers)) for (const row of container.querySelectorAll(':scope > [data-custom-field]')) rememberControls(row);
      const positions = new Map([...(result.builtin_fields || []), ...result.tasks].map(field => [field.native_field || field.id, field.position]));
      const storeFields = fieldContainers.store_data;
      storeFields.append(...[...storeFields.children].sort((a, b) => positions.get(a.dataset.inspectionField || a.dataset.customField) - positions.get(b.dataset.inspectionField || b.dataset.customField)));
      if (focusedId) {
        const replacement = document.getElementById(focusedId);
        replacement?.focus({ preventScroll: true });
        if (replacement?.type === 'text' && typeof selectionStart === 'number') replacement.setSelectionRange(selectionStart, selectionEnd);
      }
      updateChecklistProgress();
    } catch (error) {
      if (currentInspectionId === inspectionId) checklistMessage.textContent = error.message;
    }
  }

  for (const buttonId of ['refresh-checklist']) document.getElementById(buttonId)?.addEventListener('click', async () => {
    if (!currentInspectionId) return;
    await Promise.all([...checklistSaves]);
    if (hasDraft(checklistContainer)) { checklistMessage.textContent = 'Save the edited checklist value before refreshing.'; return; }
    await loadInspectionChecklist(currentInspectionId);
  });

  function showAdminTab(name) {
    const section = {'store-data':'store_data', nfpa72:'nfpa72', compliance:'compliance'}[name];
    const tasksPanel = document.querySelector('#admin-panel-inspection-tasks');
    tasksPanel.classList.toggle('hidden', !section);
    if (section) {
      document.querySelector('#admin-panel-' + name).append(tasksPanel);
      for (const group of inspectionTasksBody.querySelectorAll('.admin-data-section')) group.hidden = group.dataset.section !== section;
    }

    for (const tab of adminTabs) {
      const active = tab.id === `admin-tab-${name}`;
      tab.setAttribute('aria-selected', String(active));
      tab.tabIndex = active ? 0 : -1;
      document.getElementById(tab.getAttribute('aria-controls')).classList.toggle('hidden', !active);
    }
  }

  async function loadPanelTypes(supplied = null) {
    const response = supplied ? { ok: true } : await fetch('/api/point-lists/types');
    const result = supplied || await response.json();
    if (!response.ok || result.error) throw new Error(result.error || 'Unable to load panel types.');
    rememberResponse('/api/point-lists/types', result);
    const types = result.panel_types || [];
    availablePanelTypes = types;
    for (const select of document.querySelectorAll('select[name=point_list_category]')) {
      const selected = select.value || 'Combo';
      select.replaceChildren();
      for (const item of types) {
        select.add(new Option(item.name, item.name, item.name === 'Combo', item.name === selected));
      }
      if (!select.value && types.length) select.value = types[0].name;
      select.disabled = !types.length;
    }
    panelTypesBody?.replaceChildren();
    for (const item of types) {
      const row = document.createElement('tr');
      const name = document.createElement('td');
      name.textContent = item.name;
      row.append(name);
      panelTypesBody?.append(row);
    }
    for (const select of document.querySelectorAll('[data-panel-field=category]')) fillPanelTypeOptions(select, select.value);
    if (uploadPanelTarget) { const select = lists.querySelector('select'); select.value = uploadPanelTarget.category; select.disabled = true; }
    return types;
  }

  for (const [index, tab] of adminTabs.entries()) {
    tab.addEventListener('click', async () => {
      showAdminTab(tab.id.replace('admin-tab-', ''));
      if (tab.id === 'admin-tab-integrations') await window.PdfIntegrations?.refreshAdmin(true);
      if (['admin-tab-store-data','admin-tab-nfpa72','admin-tab-compliance'].includes(tab.id)) {
        inspectionTasksMessage.textContent = '';
        try { await loadAdminInspectionTasks(); }
        catch (error) { inspectionTasksMessage.textContent = error.message; }
      }
      if (tab.id === 'admin-tab-panel-types') {
        panelTypeMessage.textContent = '';
        try { await loadPanelTypes(); }
        catch (error) { panelTypeMessage.textContent = error.message; }
      }
    });
    tab.addEventListener('keydown', (event) => {
      let next;
      if (event.key === 'ArrowRight') next = (index + 1) % adminTabs.length;
      if (event.key === 'ArrowLeft') next = (index + adminTabs.length - 1) % adminTabs.length;
      if (event.key === 'Home') next = 0;
      if (event.key === 'End') next = adminTabs.length - 1;
      if (next === undefined) return;
      event.preventDefault();
      adminTabs[next].focus();
      adminTabs[next].click();
    });
  }

  addPanelTypeForm?.addEventListener('submit', async (event) => {
    event.preventDefault();
    if (addPanelTypeButton.disabled) return;
    addPanelTypeButton.disabled = true;
    panelTypeMessage.textContent = 'Adding panel type...';
    try {
      const response = await fetch('/api/admin/panel-types', {
        method: 'POST', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ name: panelTypeName.value }),
      });
      const result = await response.json();
      if (!response.ok || result.error) throw new Error(result.error || 'Unable to add panel type.');
      addPanelTypeForm.reset();
      await loadPanelTypes();
      panelTypeMessage.textContent = `Added ${result.panel_type.name}.`;
    } catch (error) {
      panelTypeMessage.textContent = error.message;
    } finally {
      addPanelTypeButton.disabled = false;
    }
  });

  async function openAdminScreen() {
    if (!canAdminister()) return;
    adminMessage.textContent = '';
    showAdminTab('users');
    closeAdminAddUserModal();
    const requestId = ++navigationId;
    await loadAdminSettings();
    if (requestId !== navigationId || !canAdminister()) return;
    await loadAdminUsers();
    if (requestId === navigationId) showScreen('admin');
  }

  async function ensureSession() {
    const response = await fetch('/api/auth/me');
    const payload = await response.json();
    if (!payload.authenticated) {
      currentUser = null;
      updateUserChrome();
      showScreen('login');
      return false;
    }
    currentUser = payload.user;
    updateUserChrome();
    if (currentUser.force_password_reset) {
      loginMessage.textContent = 'Password reset is required before continuing.';
      passwordResetForm?.classList.remove('hidden');
      loginForm?.classList.add('hidden');
      showScreen('login');
      return false;
    }
    passwordResetForm?.classList.add('hidden');
    loginForm?.classList.remove('hidden');
    return true;
  }

  resetCancel.addEventListener('click', () => resetDialog.close());
  resetDialog.addEventListener('cancel', event => {
    if (resetConfirm.disabled) event.preventDefault();
  });
  resetDialog.addEventListener('close', () => {
    if (!resetDialog.open) resetConfirm.onclick = null;
  });

  function showResetDialog(user, onReset) {
    const self = user.id === currentUser.id;
    const title = document.querySelector('#user-reset-title');
    const description = document.querySelector('#user-reset-description');
    const error = document.querySelector('#user-reset-error');
    document.querySelector('#user-reset-name').textContent = user.username;
    document.querySelector('#user-reset-email').textContent = user.email;
    resetDialog.classList.remove('complete');
    title.textContent = self ? 'Reset your password?' : 'Reset password?';
    description.textContent = self
      ? 'You’ll be signed out on all devices. Sign in with the default password to choose a new one.'
      : 'This signs the user out on all devices. They’ll need the default password to sign in and choose a new one.';
    error.textContent = '';
    resetCancel.textContent = 'Cancel';
    resetConfirm.hidden = false;
    resetConfirm.onclick = async () => {
      resetCancel.disabled = resetConfirm.disabled = true;
      resetConfirm.textContent = 'Resetting…';
      error.textContent = '';
      try {
        await onReset();
      } catch (failure) {
        error.textContent = failure.message || 'Could not reset the password. Please try again.';
        return;
      } finally {
        resetCancel.disabled = resetConfirm.disabled = false;
        resetConfirm.textContent = 'Reset Password';
      }
      if (self && currentUser?.id === user.id) {
        resetDialog.close();
        currentUser = null;
        updateUserChrome();
        showScreen('login');
        loginMessage.textContent = 'Password reset. Sign in with the default password to choose a new one.';
        return;
      }
      if (!resetDialog.open) return;
      resetDialog.classList.add('complete');
      title.textContent = 'Password reset';
      description.textContent = 'The user is signed out. They’ll choose a new password after signing in with the default password.';
      adminMessage.textContent = `Password reset for ${user.username}.`;
      resetConfirm.hidden = true;
      resetCancel.textContent = 'Done';
      resetCancel.focus();
    };
    resetDialog.showModal();
  }

  function adminUserRow(user) {
    const row = document.querySelector('#admin-user-row').content.firstElementChild.cloneNode(true);
    row.dataset.userId = user.id;
    const idInput = row.querySelector('input[type=text]');
    const email = row.querySelector('input[type=email]');
    const admin = row.querySelector('input[type=checkbox]');
    const status = row.querySelector('select');
    const edit = row.querySelector('.edit-user');
    const save = row.querySelector('.save-user');
    const reset = row.querySelector('.reset-user-password');
    const self = user.id === currentUser.id;
    const url = `/api/admin/users/${user.id}`;

    function setMode(editing, busy = false) {
      row.classList.toggle('editing', editing);
      idInput.readOnly = email.readOnly = !editing || busy;
      admin.disabled = status.disabled = !editing || busy || self;
      edit.disabled = busy;
      edit.title = editing ? 'Cancel edits' : 'Edit user';
      edit.setAttribute('aria-label', edit.title);
      edit.setAttribute('aria-pressed', String(editing));
      save.disabled = !editing || busy;
      reset.disabled = editing || busy;
      if (editing) return;
      idInput.value = idInput.title = user.username;
      email.value = email.title = user.email;
      admin.checked = user.is_admin;
      status.value = user.status;
      for (const [field, label] of [[idInput, 'User ID'], [email, 'Email'], [admin, 'Admin access'], [status, 'Status']]) {
        field.setAttribute('aria-label', `${label} for ${user.email}`);
      }
      rememberControls(row);
    }

    async function patch(changes) {
      const response = await fetch(url, {
        method: 'PATCH', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(changes),
      });
      const result = await response.json();
      if (!response.ok) throw new Error(result.error || result.detail || 'Updating user failed.');
      user = result.user;
      if (self && currentUser?.id === user.id) {
        currentUser = {...currentUser, ...user};
        updateUserChrome();
      }
    }

    edit.addEventListener('click', () => {
      adminMessage.textContent = '';
      setMode(!row.classList.contains('editing'));
      if (!idInput.readOnly) idInput.focus();
    });
    row.addEventListener('keydown', (event) => {
      if (event.key === 'Escape' && !save.disabled) edit.click();
    });
    save.addEventListener('click', async () => {
      const deleting = status.value === 'Delete';
      if (deleting) {
        if (!window.confirm(`Permanently delete ${user.username} (${user.email})? This cannot be undone.`)) return;
      } else if (!idInput.reportValidity() || !email.reportValidity()) return;
      setMode(true, true);
      try {
        if (deleting) {
          const response = await fetch(url + '?confirmed=true', { method: 'DELETE' });
          if (!response.ok) throw new Error((await response.json()).error || 'Deleting user failed.');
          row.remove();
          adminMessage.textContent = `Deleted ${user.username}.`;
          return;
        }
        const changes = {};
        if (idInput.value !== user.username) changes.username = idInput.value;
        if (email.value !== user.email) changes.email = email.value;
        if (admin.checked !== user.is_admin) changes.is_admin = admin.checked;
        if (status.value !== user.status) changes.status = status.value;
        await patch(changes);
        setMode(false);
        adminMessage.textContent = `Saved ${user.username}.`;
      } catch (error) {
        setMode(true);
        adminMessage.textContent = error.message;
      }
    });
    reset.addEventListener('click', () => {
      showResetDialog(user, () => patch({ reset_password: true }));
    });
    setMode(false);
    return row;
  }

  async function loadAdminUsers(supplied = null) {
    const response = supplied ? { ok: true } : await fetch('/api/admin/users');
    const payload = supplied || await response.json();
    if (!response.ok || payload.error) {
      adminMessage.textContent = payload.error || payload.detail || 'Unable to load users.';
      return;
    }
    if (resetDialog.open) return;
    rememberResponse('/api/admin/users', payload);
    const users = payload.users || [];
    const drafts = new Map(Array.from(adminUsersBody.querySelectorAll('tr.editing'), row => [row.dataset.userId, row]));
    adminUsersBody.replaceChildren(...users.map(user => drafts.get(user.id) || adminUserRow(user)));
  }

  async function loadAdminSettings(supplied = null) {
    const response = supplied ? { ok: true } : await fetch('/api/admin/settings');
    const payload = supplied || await response.json();
    if (!response.ok || payload.error) {
      adminMessage.textContent = payload.error || payload.detail || 'Unable to load admin settings.';
      return;
    }
    rememberResponse('/api/admin/settings', payload);
    if (adminDefaultPassword) {
      adminDefaultPassword.value = payload.default_password || '';
    }
    if (adminForceResetDefault) {
      adminForceResetDefault.checked = Boolean(payload.force_password_reset_default);
    }
    rememberControls(document.querySelector('.settings-row'));
  }

  async function saveAdminSettings() {
    if (!adminDefaultPassword || !adminForceResetDefault) {
      return;
    }
    const candidate = adminDefaultPassword.value || '';
    const response = await fetch('/api/admin/settings', {
      method: 'PATCH',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        default_password: candidate,
        force_password_reset_default: adminForceResetDefault.checked,
      }),
    });
    const payload = await response.json();
    if (!response.ok || payload.error) {
      adminMessage.textContent = payload.error || payload.detail || 'Saving admin settings failed.';
      return;
    }
    adminDefaultPassword.value = payload.default_password || candidate;
    adminForceResetDefault.checked = Boolean(payload.force_password_reset_default);
    adminMessage.textContent = 'Global admin settings updated.';
  }

  function openAdminAddUserModal() {
    if (!adminAddUserModal || !adminAddUserEmail) {
      return;
    }
    adminAddUserId.value = '';
    adminAddUserMessage.textContent = '';
    adminAddUserEmail.value = '';
    adminAddUserModal.classList.add('open');
    adminAddUserId.focus();
  }

  function closeAdminAddUserModal() {
    adminAddUserModal?.classList.remove('open');
  }

  let dashboardSort = { key: 'due_date', direction: 1 };
  const dashboardBody = document.querySelector('#inspection-dashboard-body');
  const dashboardSortButtons = document.querySelectorAll('[data-inspection-sort]');
  const dashboardCollator = new Intl.Collator(undefined, { numeric: true, sensitivity: 'base' });
  const dashboardValue = (item, key) => key === 'reasons' ? (item.reasons || []).join('; ') : String(item[key] || '').trim();

  const searchText = value => String(value || '').normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase();
  function matchesInspectionSearch(item, query) {
    const [year, month] = String(item.start_date || '').split('-');
    const monthYear = query.match(/^(\d{1,2})[\s/.-]+(\d{4})$/);
    if (monthYear) return Number(monthYear[1]) === Number(month) && monthYear[2] === year;
    const yearMonth = query.match(/^(\d{4})[\s/.-]+(\d{1,2})$/);
    if (yearMonth) return yearMonth[1] === year && Number(yearMonth[2]) === Number(month);
    const monthNames = ['january', 'february', 'march', 'april', 'may', 'june', 'july', 'august', 'september', 'october', 'november', 'december'];
    const fields = [item.store_number, item.city];
    const monthName = monthNames[Number(month) - 1] || '';
    const terms = searchText(query).split(/[\s/.,-]+/).filter(Boolean);
    return terms.every(term => fields.some(field => searchText(field).includes(term))
      || (/^\d{3,4}$/.test(term) && year.startsWith(term))
      || (/^\d{1,2}$/.test(term) && Number(term) === Number(month))
      || (/^[a-z]+$/.test(term) && monthName.startsWith(term)));
  }
  inspectionSearch.addEventListener('input', () => renderInspectionDashboard());

  function renderInspectionDashboard() {
    const focusedId = dashboardBody.contains(document.activeElement) ? document.activeElement.dataset.inspectionId : null;
    const { key, direction } = dashboardSort;
    const query = inspectionSearch.value.trim();
    const available = inspectionOptions.filter(item => item.status !== 'deleted' && (query || item.workflow_status !== 'Closed'));
    const rows = available.filter(item => matchesInspectionSearch(item, query));
    document.querySelector('#inspection-search-results').textContent = `${rows.length} of ${available.length} ${query ? 'inspections (including closed)' : 'non-closed inspections'}`;
    rows.sort((a, b) => {
      const left = dashboardValue(a, key), right = dashboardValue(b, key);
      if (!left && right) return 1;
      if (left && !right) return -1;
      // ISO date strings sort chronologically without local-time conversion.
      const order = key.endsWith('_date') ? (left < right ? -1 : left > right ? 1 : 0) : dashboardCollator.compare(left, right);
      return order * direction || dashboardCollator.compare(a.name, b.name) || a.id.localeCompare(b.id);
    });
    dashboardSortButtons.forEach(button => button.closest('th').setAttribute('aria-sort',
      button.dataset.inspectionSort === key ? (direction === 1 ? 'ascending' : 'descending') : 'none'));
    const fragment = document.createDocumentFragment();
    for (const item of rows) {
      const row = document.createElement('tr');
      for (const field of ['name', 'inspector_name', 'workflow_status', 'reasons', 'start_date', 'due_date']) {
        const cell = document.createElement('td');
        if (field === 'name') {
          const link = document.createElement('a');
          link.href = '#';
          link.dataset.inspectionId = item.id;
          link.textContent = item.name;
          link.addEventListener('click', async event => {
            event.preventDefault();
            homeMessage.textContent = '';
            try { await openInspection(item.id); }
            catch (error) { homeMessage.textContent = error.message || 'Unable to open inspection. Please try again.'; }
          });
          cell.append(link);
        } else {
          const value = dashboardValue(item, field);
          cell.textContent = value && field.endsWith('_date') ? `${value.slice(5, 7)}/${value.slice(8, 10)}/${value.slice(0, 4)}` : value || '—';
        }
        row.append(cell);
      }
      fragment.append(row);
    }
    if (!rows.length) {
      const row = document.createElement('tr'), cell = document.createElement('td');
      cell.colSpan = 6;
      cell.textContent = query ? 'No inspections match your search.' : 'No non-closed inspections.';
      row.append(cell); fragment.append(row);
    }
    dashboardBody.replaceChildren(fragment);
    if (focusedId) [...dashboardBody.querySelectorAll('a')].find(link => link.dataset.inspectionId === focusedId)?.focus({preventScroll: true});
  }

  dashboardSortButtons.forEach(button => button.addEventListener('click', () => {
    const key = button.dataset.inspectionSort;
    dashboardSort = {key, direction: dashboardSort.key === key ? -dashboardSort.direction : 1};
    renderInspectionDashboard();
  }));

  async function loadInspections(supplied = null) {
    const response = supplied ? { ok: true } : await fetch('/api/inspections');
    const items = supplied || await response.json();
    if (!response.ok || !Array.isArray(items)) return;
    rememberResponse('/api/inspections', items);
    inspectionOptions = items;
    renderInspectionDashboard();

  }

  function openDeleteInspectionModal(selectedId = null) {
    if (!deleteInspectionModal || !deleteInspectionSelector) {
      return;
    }
    deleteInspectionSelector.replaceChildren();
    if (!inspectionOptions.length) {
      deleteInspectionSelector.add(new Option('No inspections available', ''));
      deleteInspectionSelector.disabled = true;
      confirmDeleteInspectionButton.disabled = true;
    } else {
      for (const item of inspectionOptions) {
        deleteInspectionSelector.add(new Option(formatInspectionLabel(item), item.id));
      }
      deleteInspectionSelector.disabled = false;
      confirmDeleteInspectionButton.disabled = false;
      deleteInspectionSelector.value = selectedId || inspectionOptions[0].id;
    }
    deleteInspectionModal.classList.add('open');
  }

  function closeDeleteInspectionModal() {
    deleteInspectionModal?.classList.remove('open');
  }

  function closeNewInspection() {
    if (savingNewInspection) return;
    newInspectionModal.classList.remove('open');
    newInspectionForm.reset();
    newInspectionMessage.textContent = '';
  }

  newInspectionForm?.addEventListener('submit', async (event) => {
    event.preventDefault();
    if (savingNewInspection) return;
    savingNewInspection = true;
    saveNewInspectionButton.disabled = true;
    cancelNewInspectionButton.disabled = true;
    newInspectionMessage.textContent = 'Saving inspection...';
    let savedId = null;
    try {
      const response = await fetch('/api/inspections/blank', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(Object.fromEntries(new FormData(newInspectionForm))),
      });
      const result = await response.json();
      if (!response.ok || result.error) {
        throw new Error(result.error || (Array.isArray(result.detail)
          ? result.detail.map((item) => item.msg).join(' ')
          : result.detail) || 'Saving inspection failed.');
      }
      savedId = result.id;
    } catch (error) {
      newInspectionMessage.textContent = error.message || 'Saving inspection failed.';
    } finally {
      savingNewInspection = false;
      saveNewInspectionButton.disabled = false;
      cancelNewInspectionButton.disabled = false;
    }
    if (savedId) {
      closeNewInspection();
      await loadInspections();
      await openInspection(savedId);
    }
  });

  cancelNewInspectionButton?.addEventListener('click', closeNewInspection);
  newInspectionModal?.addEventListener('click', (event) => {
    if (event.target === newInspectionModal) closeNewInspection();
  });
  document.addEventListener('keydown', (event) => {
    if (event.key === 'Escape' && newInspectionModal?.classList.contains('open')) {
      closeNewInspection();
    }
  });

  async function addPointsListToInspection() {
    if (!currentInspectionId) {
      message.textContent = 'Open an inspection before adding a Points List.';
      return false;
    }

    const firstRow = lists?.querySelector('.point-list');
    const category = firstRow?.querySelector('select')?.value || '';
    const file = firstRow?.querySelector('input[type=file]')?.files?.[0];
    if (!category || !file) {
      message.textContent = 'Choose Security Panel Type and file before finishing review.';
      return false;
    }

    message.textContent = 'Adding Points List...';
    const data = new FormData();
    if (!uploadPanelTarget || uploadPanelTarget.inspectionId !== currentInspectionId) { message.textContent = 'Choose a panel from the Panel tab first.'; return false; }
    data.append('panel_number', String(uploadPanelTarget.number));
    data.append('point_list_category', category);
    data.append('points_file', file);
    data.append('point_decisions', decisionField.value || '[]');
    data.append('preview_id', previewLists[selectedListIndex]?.preview_id || '');

    const response = await fetch(`/api/inspections/${currentInspectionId}/point-lists`, {
      method: 'POST',
      body: data,
    });
    const result = await response.json();
    if (!response.ok || result.error) {
      if (response.status === 409) previewInputSignature = null;
      message.textContent = result.error || result.detail || 'Adding Points List failed.';
      summary.textContent = message.textContent;
      return false;
    }

    modal.classList.remove('open');
    await openInspection(currentInspectionId, result.point_list_id || null);
    uploadPanelTarget = null;
    activateInspectionTab('panel-section');
    resetCreateForm();
    inspectionMessage.textContent = `Points List added: ${formatPointListLabel({ category, filename: result.filename || 'uploaded file' })}.`;
    return true;
  }

  function updateDeviceCellStatus(cell, point) {
    const marked = Boolean(point.device_highlighted);
    const missing = marked && Boolean(point.device_event_missing);
    cell.classList.toggle('device-highlighted', marked);
    cell.classList.toggle('device-event-missing', missing);
    cell.setAttribute('aria-pressed', String(marked));
    cell.title = `${missing ? 'No pending or accepted event time. ' : ''}Double-click to toggle the highlight. Keyboard: Enter or Space.`;
  }

  const deletePointDialog = document.querySelector('#delete-point-dialog');
  const confirmDeletePoint = document.querySelector('#confirm-delete-point');
  const cancelDeletePoint = document.querySelector('#cancel-delete-point');
  const deletePointMessage = document.querySelector('#delete-point-message');
  let pointDeletion = null;
  cancelDeletePoint.addEventListener('click', () => deletePointDialog.close());
  deletePointDialog.addEventListener('close', () => { pointDeletion = null; });
  deletePointDialog.addEventListener('cancel', (event) => {
    if (confirmDeletePoint.disabled) event.preventDefault();
  });
  confirmDeletePoint.addEventListener('click', async () => {
    if (!pointDeletion || confirmDeletePoint.disabled) return;
    const target = pointDeletion;
    confirmDeletePoint.disabled = cancelDeletePoint.disabled = true;
    deletePointMessage.textContent = 'Deleting row...';
    try {
      const response = await fetch(`/api/inspections/${target.inspectionId}/point-lists/${target.pointListId}/points/${target.id}`, {
        method: 'DELETE', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ confirmed: true }),
      });
      const result = await response.json();
      if (!response.ok) throw new Error(result.detail || 'Deleting row failed.');
      if (currentInspectionId === target.inspectionId && currentPointListId === target.pointListId) {
        viewVersion++;
        inspectionPoints = inspectionPoints.filter((point) => point.id !== target.id);
        for (const address of pendingEventDates.keys()) {
          if (!inspectionPoints.some((point) => Number(point.address) === address)) pendingEventDates.delete(address);
        }
        liveSnapshots.delete('accepted-points');
        renderVisibleAcceptedPoints();
        inspectionMessage.textContent = 'Row deleted. Other row edits are unchanged.';
      }
      deletePointDialog.close();
    } catch (error) {
      deletePointMessage.textContent = `${error.message || 'Connection interrupted.'} Please try again.`;
    } finally {
      confirmDeletePoint.disabled = cancelDeletePoint.disabled = false;
    }
  });

  function updateAcceptedTimeCell(cell, point) {
    if (!cell) return;
    const accepted = Boolean(String(point.event_date || '').trim());
    cell.textContent = accepted ? '✓' : '';
    const label = accepted ? 'Accepted test time recorded' : 'No accepted test time';
    cell.setAttribute('aria-label', label);
    cell.title = label;
  }

  const newPointDrafts = new Map();
  const addingPoints = new Set();

  function appendNewPointRow() {
    if (!tableEditable || !currentPointListId) return;
    const inspectionId = currentInspectionId;
    const pointListId = currentPointListId;
    const key = `${inspectionId}/${pointListId}`;
    if (!newPointDrafts.has(key)) newPointDrafts.set(key, {});
    const draft = newPointDrafts.get(key);
    const row = document.createElement('tr');
    row.className = 'new-point-row';
    const indicator = document.createElement('td');
    indicator.className = 'accepted-time-cell';
    row.append(indicator);
    for (const [field, label] of [['text', 'Device Type'], ['address', 'Address'], ['location', 'Location'], ['event_date', 'Test Result']]) {
      const cell = document.createElement('td');
      const input = document.createElement('input');
      input.className = 'location-input';
      input.setAttribute('aria-label', `New point ${label}`);
      input.placeholder = label;
      input.value = draft[field] || '';
      input.disabled = addingPoints.has(key);
      input.addEventListener('input', () => { draft[field] = input.value; });
      cell.append(input);
      row.append(cell);
    }
    const action = document.createElement('td');
    const button = document.createElement('button');
    button.type = 'button';
    button.textContent = '+';
    button.className = 'add-point-button';
    button.setAttribute('aria-label', 'Add point');
    button.disabled = addingPoints.has(key);
    button.addEventListener('click', async () => {
      if (addingPoints.has(key)) return;
      addingPoints.add(key);
      row.querySelectorAll('input, button').forEach((control) => { control.disabled = true; });
      try {
        const response = await fetch(`/api/inspections/${inspectionId}/point-lists/${pointListId}/points`, {
          method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(draft),
        });
        const point = await response.json();
        if (!response.ok) throw new Error(point.detail || 'Adding point failed.');
        newPointDrafts.delete(key);
        if (currentInspectionId === inspectionId && currentPointListId === pointListId) {
          viewVersion++;
          if (!inspectionPoints.some((item) => item.id === point.id)) inspectionPoints.push({
            ...point, serverValues: { ...point }, editableText: point.text,
            editableAddress: point.address, editableEventDate: point.event_date,
          });
          liveSnapshots.delete('accepted-points');
          inspectionMessage.textContent = `Point ${point.address} added.`;
        }
      } catch (error) {
        if (currentInspectionId === inspectionId && currentPointListId === pointListId) inspectionMessage.textContent = error.message || 'Connection interrupted. Please try again.';
      } finally {
        addingPoints.delete(key);
        if (currentInspectionId === inspectionId && currentPointListId === pointListId) renderVisibleAcceptedPoints();
      }
    });
    action.append(button);
    row.append(action);
    acceptedPointsBody.append(row);
  }

  function renderVisibleAcceptedPoints() {
    syncEventResultActions();
    const scrollRegion = document.querySelector('#points-table-scroll');
    const previousScroll = scrollRegion.scrollLeft;
    acceptedPointsBody.closest('table').classList.toggle('table-editing', tableEditable);
    document.querySelector('#accepted-point-delete-heading').hidden = !tableEditable;
    acceptedPointsBody.replaceChildren();
    const pointsToRender = showMissingOnly
      ? inspectionPoints.filter((point) => {
          const pointKey = Number(point.address);
          const pending = Number.isFinite(pointKey) ? pendingEventDates.get(pointKey) : undefined;
          return !(point.event_date || pending);
        })
      : inspectionPoints;

    if (!pointsToRender.length) {
      const row = document.createElement('tr');
      const cell = document.createElement('td');
      cell.colSpan = tableEditable ? 6 : 5;
      cell.textContent = showMissingOnly
        ? 'All accepted points currently have dates. Click Show All Points to view every point.'
        : 'No accepted points recorded yet.';
      row.append(cell);
      acceptedPointsBody.append(row);
      appendNewPointRow();
      return;
    }
    for (const point of pointsToRender) {
      const row = document.createElement('tr');
      const text = document.createElement('td');
      text.className = 'device-type-cell';
      text.dataset.pointId = point.id;
      updateDeviceCellStatus(text, point);
      text.tabIndex = 0;
      text.setAttribute('role', 'button');
      text.setAttribute('aria-pressed', String(Boolean(point.device_highlighted)));

      const inspectionId = currentInspectionId;
      const pointListId = currentPointListId;
      const toggleHighlight = async () => {
        if (point.highlightSaving) return;
        point.highlightSaving = true;
        const previous = Boolean(point.device_highlighted);
        const previousMissing = Boolean(point.device_event_missing);
        const applyHighlight = (value) => {
          point.device_highlighted = value;
          point.device_event_missing = value === previous ? previousMissing : false;
          updateDeviceCellStatus(text, point);
        };
        applyHighlight(!previous);
        try {
          const response = await fetch(`/api/inspections/${inspectionId}/point-lists/${pointListId}/points/${point.id}/highlight`, {
            method: 'PATCH',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ highlighted: !previous }),
          });
          if (!response.ok) throw new Error('Saving Device Type highlight failed. Please try again.');
        } catch (error) {
          applyHighlight(previous);
          if (currentInspectionId === inspectionId && currentPointListId === pointListId) inspectionMessage.textContent = error.message;
        } finally {
          point.highlightSaving = false;
        }
      };
      text.addEventListener('dblclick', toggleHighlight);
      text.addEventListener('keydown', (event) => {
        if (event.target === text && (event.key === 'Enter' || event.key === ' ')) {
          event.preventDefault();
          toggleHighlight();
        }
      });
      const textValue = point.editableText ?? point.text ?? '';
      if (tableEditable) {
        const textInput = document.createElement('input');
        textInput.type = 'text';
        textInput.className = 'location-input';
        textInput.value = textValue;
        textInput.addEventListener('input', () => {
          point.editableText = textInput.value;
        });
        text.append(textInput);
      } else {
        text.textContent = textValue;
      }

      const address = document.createElement('td');
      const addressValue = point.editableAddress ?? point.address ?? '';
      if (tableEditable) {
        const addressInput = document.createElement('input');
        addressInput.type = 'text';
        addressInput.className = 'location-input';
        addressInput.value = addressValue;
        addressInput.addEventListener('input', () => {
          point.editableAddress = addressInput.value;
        });
        address.append(addressInput);
      } else {
        address.textContent = addressValue;
      }

      const locationCell = document.createElement('td');
      const locationValue = point.location ?? '';
      if (tableEditable) {
        const locationInput = document.createElement('input');
        locationInput.type = 'text';
        locationInput.className = 'location-input';
        locationInput.value = locationValue;
        locationInput.placeholder = 'Enter location';
        locationInput.addEventListener('input', () => {
          point.location = locationInput.value;
        });
        locationCell.append(locationInput);
      } else {
        locationCell.textContent = locationValue;
      }

      const eventDate = document.createElement('td');
      const pointKey = Number(point.address);
      const pending = Number.isFinite(pointKey) ? pendingEventDates.get(pointKey) : undefined;
      const savedEventValue = String(point.editableEventDate ?? point.event_date ?? '').trim();
      const eventValue = savedEventValue || (pending ? `${pending} (pending)` : '');
      if (tableEditable) {
        const eventDateInput = document.createElement('input');
        eventDateInput.type = 'text';
        eventDateInput.className = 'location-input';
        eventDateInput.value = eventValue;
        eventDateInput.addEventListener('input', () => {
          point.editableEventDate = eventDateInput.value;
        });
        eventDate.append(eventDateInput);
      } else {
        eventDate.textContent = eventValue;
      }

      const acceptedTimeCell = document.createElement('td');
      acceptedTimeCell.className = 'accepted-time-cell';
      updateAcceptedTimeCell(acceptedTimeCell, point);
      row.append(acceptedTimeCell, text, address, locationCell, eventDate);
      if (tableEditable) {
        const deleteCell = document.createElement('td');
        const deleteButton = document.createElement('button');
        deleteButton.type = 'button';
        deleteButton.className = 'delete-point-button';
        deleteButton.textContent = 'X';
        deleteButton.setAttribute('aria-label', `Delete point ${point.address}`);
        deleteButton.addEventListener('click', () => {
          pointDeletion = { id: point.id, inspectionId, pointListId };
          document.querySelector('#delete-point-description').textContent = `Point ${point.address}: ${point.editableText ?? point.text}`;
          deletePointMessage.textContent = '';
          deletePointDialog.showModal();
          cancelDeletePoint.focus();
        });
        deleteCell.append(deleteButton);
        row.append(deleteCell);
      }
      acceptedPointsBody.append(row);
    }
    appendNewPointRow();
    scrollRegion.scrollLeft = previousScroll;
  }

  function renderAcceptedPoints(points) {
    rememberResponse('accepted-points', points);
    pendingEventDates = new Map((points || []).filter((point) => point.pending_event_date && !point.event_date).map((point) => [Number(point.address), point.pending_event_date]));
    inspectionPoints = (points || []).map((point) => ({
      ...point,
      id: point.id ?? '',
      serverValues: { ...point },
      editableText: point.editableText ?? point.text ?? '',
      editableAddress: point.editableAddress ?? (point.address ?? ''),
      location: point.location ?? '',
      editableEventDate: point.editableEventDate ?? point.event_date ?? '',
    }));
    renderVisibleAcceptedPoints();
  }

  function syncTableEditButtons() {
    if (editTableButton) {
      editTableButton.disabled = tableEditable;
    }
    if (saveTableButton) {
      saveTableButton.disabled = !tableEditable;
    }
  }

  function setEventFileName() {
    if (!eventFileName) {
      return;
    }
    const file = eventFile?.files?.[0];
    eventFileName.textContent = file ? file.name : 'No file selected';
  }

  function renderPdfTemplateFields() {
    if (!pdfTemplateFieldsContainer) {
      return;
    }
    pdfTemplateFieldsContainer.replaceChildren();
    if (!activePdfTemplateFieldNames.length) {
      const empty = document.createElement('div');
      empty.className = 'nfpa-fields-empty';
      empty.textContent = 'No editable PDF fields were found for this template.';
      pdfTemplateFieldsContainer.append(empty);
      return;
    }

    for (const fieldName of activePdfTemplateFieldNames) {
      const row = document.createElement('div');
      row.className = 'nfpa-field-row form-field';
      const label = document.createElement('label');
      label.textContent = `${fieldName}:`;
      label.setAttribute('for', `pdf-field-${fieldName}`);
      const input = document.createElement('input');
      input.type = 'text';
      input.id = `pdf-field-${fieldName}`;
      input.value = String(activePdfTemplateFields[fieldName] || '');
      input.addEventListener('input', () => {
        activePdfTemplateFields[fieldName] = input.value;
      });
      row.append(label, input);
      pdfTemplateFieldsContainer.append(row);
    }
  }

  function refreshPdfTemplatePreviewFrame() {
    if (!pdfTemplatePreviewFrame || !currentInspectionId || !activePdfTemplateKey) {
      return;
    }
    const stamp = Date.now();
    pdfTemplatePreviewFrame.src = `/api/inspections/${currentInspectionId}/pdf-templates/${encodeURIComponent(activePdfTemplateKey)}/preview?ts=${stamp}&nfpa_form_id=${encodeURIComponent(selectedNfpaForm)}`;
  }

  async function loadPdfTemplateDraft() {
    if (!currentInspectionId) {
      return { error: 'No inspection selected.' };
    }
    let response;
    try {
      response = await fetch(`/api/inspections/${currentInspectionId}/pdf-templates/${encodeURIComponent(activePdfTemplateKey)}?nfpa_form_id=${encodeURIComponent(selectedNfpaForm)}`);
    } catch {
      return { error: 'Unable to reach server while loading PDF template.' };
    }

    let payload;
    try {
      payload = await response.json();
    } catch {
      return { error: `PDF template endpoint returned an invalid response (${response.status}).` };
    }

    if (!response.ok || payload.error) {
      const detail = payload.error || payload.detail || '';
      if (response.status === 404 || String(detail).toLowerCase() === 'not found') {
        return { error: detail || 'PDF template API is not available on this server yet. Restart local API or deploy latest updates.' };
      }
      return { error: detail || 'Unable to load PDF template.' };
    }

    activePdfTemplateFieldNames = Array.isArray(payload.field_names) ? payload.field_names : [];
    activePdfTemplateFields = payload.fields || {};
    renderPdfTemplateFields();
    rememberControls(pdfTemplateFieldsContainer);
    refreshPdfTemplatePreviewFrame();
    return { payload };
  }

  async function savePdfTemplateDraft() {
    if (!currentInspectionId) {
      nfpaDraftMessage.textContent = 'No inspection selected.';
      return false;
    }
    nfpaDraftMessage.textContent = 'Saving PDF fields...';
    const response = await fetch(`/api/inspections/${currentInspectionId}/pdf-templates/${encodeURIComponent(activePdfTemplateKey)}?nfpa_form_id=${encodeURIComponent(selectedNfpaForm)}`, {
      method: 'PUT',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ fields: activePdfTemplateFields }),
    });
    const payload = await response.json();
    if (!response.ok || payload.error) {
      nfpaDraftMessage.textContent = payload.error || payload.detail || 'Saving PDF fields failed.';
      return false;
    }
    activePdfTemplateFields = payload.fields || activePdfTemplateFields;
    rememberControls(pdfTemplateFieldsContainer);
    nfpaDraftMessage.textContent = `Saved. ${payload.updated_at ? `Updated ${payload.updated_at}` : ''}`.trim();
    refreshPdfTemplatePreviewFrame();
    return true;
  }

  async function openNfpaDraftModal() {
    if (!currentInspectionId) {
      inspectionMessage.textContent = 'Open an inspection before editing NFPA PDF fields.';
      return;
    }
    nfpaDraftModal?.classList.add('open');
    activePdfTemplateKey = (pdfTemplateKeySelect?.value || 'nfpa72').trim() || 'nfpa72';
    nfpaDraftMessage.textContent = 'Loading embedded editor...';
    const loaded = await loadPdfTemplateDraft();
    if (loaded.error) {
      nfpaDraftMessage.textContent = loaded.error;
      inspectionMessage.textContent = loaded.error;
      return;
    }
    nfpaDraftMessage.textContent = loaded.payload?.updated_at
      ? `Loaded saved draft. Last update: ${loaded.payload.updated_at}`
      : 'Template loaded. Edit fields and click Save.';
    inspectionMessage.textContent = '';
  }

  function closeNfpaDraftModal() {
    nfpaDraftModal?.classList.remove('open');
  }

  function syncMissingToggleLabel() {
    if (!inspectionMenuToggleMissingOption) {
      return;
    }
    inspectionMenuToggleMissingOption.textContent = showMissingOnly ? 'Show All Points' : 'Show Missing Points Only';
  }

  function closeInspectionMenu() {
    inspectionMenu?.classList.add('hidden');
  }

  function setInspectionBusy(isBusy, text = 'Working...') {
    if (inspectionBusyText) {
      inspectionBusyText.textContent = text;
    }
    inspectionBusyOverlay?.classList.toggle('hidden', !isBusy);
  }

  function buildEditableRowsSnapshot() {
    return (inspectionPoints || []).map((point) => ({
      id: String(point.id ?? ''),
      text: String(point.editableText ?? point.text ?? '').trim(),
      address: String(point.editableAddress ?? point.address ?? '').trim(),
      location: String(point.location ?? '').trim(),
      event_date: String(point.editableEventDate ?? point.event_date ?? '').trim(),
    }));
  }

  async function savePendingEventMatches(candidate) {
    if (!currentInspectionId || !currentPointListId) {
      return { skipped: true };
    }
    const {inspectionId, pointListId, matches} = candidate;
    if (!matches.length) {
      return { skipped: true, saved: 0 };
    }

    const response = await fetch(`/api/inspections/${inspectionId}/event-dates/save`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ point_list_id: pointListId, matches }),
    });
    const result = await response.json();
    if (!response.ok || result.error) {
      return { error: result.error || result.detail || 'Saving pending event matches failed.' };
    }
    pendingEventDates = new Map();
    return { saved: Number(result.saved || 0), ignoredExisting: Number(result.ignored_existing || 0) };
  }

  async function saveAllInspectionChanges() {
    if (!currentInspectionId) {
      inspectionMessage.textContent = 'No inspection selected.';
      return;
    }
    inspectionMessage.textContent = 'Saving all changes...';
    await panelSaveQueue;
    for (const control of panelsRoot.querySelectorAll('[data-panel-field]')) {
      if (fieldBaselines.get(control) !== controlValue(control)) await savePanelField(control);
    }
    if (hasDraft(panelsRoot)) { inspectionMessage.textContent = 'Panel changes remain unsaved. Review the message on the Panel tab.'; return; }

    for (const control of checklistContainer.querySelectorAll('[data-task-id]')) {
      if (!control.disabled && fieldBaselines.get(control) !== controlValue(control)) control.dispatchEvent(new Event('change', { bubbles: true }));
    }
    if ((await Promise.all([...checklistSaves])).includes(false)) {
      inspectionMessage.textContent = 'A checklist item could not be saved. Please try again.';
      return;
    }

    await saveInspectionDetails();
    if (Object.values(detailFields()).some(control => fieldBaselines.get(control) !== controlValue(control))) return;

    if (currentPointListId) {
      const rows = buildEditableRowsSnapshot();
      const persisted = await persistAcceptedPoints(rows);
      if (persisted.error) {
        inspectionMessage.textContent = persisted.error;
        return;
      }
      tableEditable = false;
      syncTableEditButtons();
    }


    if (await window.PdfIntegrations?.saveDetails?.() === false) {
      inspectionMessage.textContent = 'Inspection data saved. Some Export Form Details remain unsaved; review the field messages.';
      return;
    }
    await openInspection(currentInspectionId, currentPointListId);
    inspectionMessage.textContent = 'All changes saved.';
  }

  async function blobLooksLikePdf(blob) {
    const headerBytes = new Uint8Array(await blob.slice(0, 5).arrayBuffer());
    const header = String.fromCharCode(...headerBytes);
    return header === '%PDF-';
  }

  async function savePdfWithDialog(blob, filename, pickedHandle = null) {
    if (!blob || blob.size <= 0) {
      throw new Error('PDF payload was empty.');
    }

    if (pickedHandle) {
      const writable = await pickedHandle.createWritable();
      await writable.write(blob);
      await writable.close();
      const savedFile = await pickedHandle.getFile();
      if (!savedFile || savedFile.size <= 0) {
        throw new Error('Save As created an empty file.');
      }
      return 'saved';
    }

    if (typeof window.showSaveFilePicker === 'function') {
      const lateHandle = await window.showSaveFilePicker({
        suggestedName: filename,
        types: [
          {
            description: 'PDF Document',
            accept: { 'application/pdf': ['.pdf'] },
          },
        ],
      });
      const writable = await lateHandle.createWritable();
      await writable.write(blob);
      await writable.close();
      const savedFile = await lateHandle.getFile();
      if (!savedFile || savedFile.size <= 0) {
        throw new Error('Save As created an empty file.');
      }
      return 'saved';
    }

    const url = URL.createObjectURL(blob);
    const anchor = document.createElement('a');
    anchor.href = url;
    anchor.download = filename;
    document.body.append(anchor);
    anchor.click();
    anchor.remove();
    URL.revokeObjectURL(url);
    return 'downloaded';
  }

  function formatPointListLabel(item) {
    return panelDisplayName(item);
  }

  reasonCheckboxes.forEach(control => control.addEventListener('change', async () => {
    if (!currentInspectionId || control.disabled) return;
    const target = {id: currentInspectionId, before: [...savedInspectionReasons],
      after: reasonCheckboxes.filter(input => input.checked).map(input => input.value)};
    pendingReasonsSave = target;
    renderInspectionReasons(target.after);
    reasonsMessage.textContent = 'Saving…';
    try {
      const response = await fetch(`/api/inspections/${target.id}/reasons`, {
        method: 'PATCH', headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({reasons: target.after, expected_reasons: target.before}),
      });
      const result = await response.json();
      if (!response.ok) throw new Error(typeof result.detail === 'string' ? result.detail : 'Unable to save reasons. Please try again.');
      if (currentInspectionId === target.id) {
        viewVersion++;
        savedInspectionReasons = result.reasons;
        reasonsMessage.textContent = 'Reasons saved.';
      }
    } catch (error) {
      if (currentInspectionId === target.id) reasonsMessage.textContent = error.message || 'Unable to save reasons. Please try again.';
    } finally {
      if (pendingReasonsSave === target) pendingReasonsSave = null;
      if (currentInspectionId === target.id) renderInspectionReasons(savedInspectionReasons);
    }
  }));
  document.addEventListener('click', event => {
    if (!reasonsMenu.contains(event.target)) reasonsMenu.open = false;
  });
  document.addEventListener('keydown', event => {
    if (event.key === 'Escape' && reasonsMenu.open) {
      reasonsMenu.open = false;
      reasonsMenu.querySelector('summary').focus();
    }
  });

  inspectionStatus.addEventListener('change', async () => {
    if (!currentInspectionId || inspectionStatus.disabled) return;
    const target = {id: currentInspectionId, before: savedInspectionStatus, after: inspectionStatus.value};
    pendingStatusSave = target;
    inspectionStatus.disabled = true;
    inspectionStatusMessage.textContent = 'Saving…';
    try {
      const response = await fetch(`/api/inspections/${target.id}/status`, {
        method: 'PATCH', headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({workflow_status: target.after, expected_status: target.before}),
      });
      const result = await response.json();
      if (!response.ok) throw new Error(typeof result.detail === 'string' ? result.detail : 'Unable to save status. Please try again.');
      if (currentInspectionId === target.id) {
        viewVersion++;
        savedInspectionStatus = result.workflow_status;
        inspectionStatus.value = savedInspectionStatus;
        fieldBaselines.set(inspectionStatus, savedInspectionStatus);
        inspectionStatusMessage.textContent = 'Status saved.';
      }
    } catch (error) {
      if (currentInspectionId === target.id) {
        inspectionStatus.value = savedInspectionStatus;
        inspectionStatusMessage.textContent = error.message || 'Unable to save status. Please try again.';
      }
    } finally {
      if (pendingStatusSave === target) pendingStatusSave = null;
      inspectionStatus.disabled = pendingStatusSave?.id === currentInspectionId;
    }
  });

  const renameDialog = document.querySelector('#rename-inspection-dialog');
  const renameInput = document.querySelector('#inspection-custom-name');
  const renameMessage = document.querySelector('#rename-inspection-message');
  const saveName = document.querySelector('#save-inspection-name');
  const cancelName = document.querySelector('#cancel-inspection-name');
  let renameTarget = null;
  document.querySelector('#rename-inspection').addEventListener('click', () => {
    if (!canAdminister() || !currentInspectionId) return;
    closeInspectionMenu();
    renameTarget = {id: currentInspectionId, name: inspectionName.textContent};
    renameInput.value = renameTarget.name;
    renameMessage.textContent = '';
    renameDialog.showModal();
    renameInput.focus();
  });
  cancelName.addEventListener('click', () => renameDialog.close());
  renameDialog.addEventListener('cancel', event => { if (saveName.disabled) event.preventDefault(); });
  document.querySelector('#rename-inspection-form').addEventListener('submit', async event => {
    event.preventDefault();
    if (!canAdminister() || !renameTarget || saveName.disabled) return;
    const target = renameTarget;
    saveName.disabled = cancelName.disabled = true;
    try {
      const response = await fetch(`/api/inspections/${target.id}/name`, {
        method: 'PATCH', headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({name: renameInput.value, expected_name: target.name}),
      });
      const result = await response.json();
      if (!response.ok) throw new Error(typeof result.detail === 'string' ? result.detail : 'Enter an inspection name between 1 and 200 characters.');
      if (currentInspectionId === target.id) {
        viewVersion++;
        inspectionName.textContent = result.name;
        inspectionMessage.textContent = 'Inspection name saved.';
      }
      renameDialog.close();
      await loadInspections();
    } catch (error) { renameMessage.textContent = error.message || 'Saving the name failed. Please try again.'; }
    finally { saveName.disabled = cancelName.disabled = false; }
  });

  let displayedPointLists = [];
  function renderInspectionPointListSelector(pointLists, selectedPointListId) {
    displayedPointLists = pointLists || [];
    if (!inspectionPointListSelector) {
      return;
    }
    inspectionPointListSelector.replaceChildren();
    for (const item of pointLists || []) {
      const label = formatPointListLabel(item);
      inspectionPointListSelector.add(new Option(label, item.id));
    }
    if (selectedPointListId) {
      inspectionPointListSelector.value = selectedPointListId;
    }
    inspectionPointListSelector.disabled = (pointLists || []).length === 0;
  }

  function asDateInputValue(rawValue) {
    if (!rawValue) {
      return '';
    }
    const text = String(rawValue);
    return text.includes('T') ? text.split('T')[0] : text;
  }

  function saveInspectionDetails() {
    const inspectionId = currentInspectionId;
    if (suppressInspectionDetailsSave || !inspectionId) return Promise.resolve();
    inspectionDetailsSaveQueue = inspectionDetailsSaveQueue.catch(() => {}).then(() => {
      if (currentInspectionId !== inspectionId) return;
      return persistInspectionDetails();
    });
    return inspectionDetailsSaveQueue;
  }

  async function persistInspectionDetails() {
    if (suppressInspectionDetailsSave || !currentInspectionId) {
      return;
    }
    const inspectionId = currentInspectionId;
    const payload = {};
    for (const [key, control] of Object.entries(detailFields())) {
      if (control.value !== fieldBaselines.get(control)) payload[key] = control.value;
    }
    if (!Object.keys(payload).length) return;
    const response = await fetch(`/api/inspections/${inspectionId}`, {
      method: 'PATCH',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({...payload, expected: Object.fromEntries(Object.keys(payload).map(key => [key, fieldBaselines.get(detailFields()[key]) ?? '']))}),
    });
    const result = await response.json();
    if (!response.ok || result.error) {
      inspectionMessage.textContent = result.error || result.detail || 'Saving inspection details failed.';
      return;
    }
    if (currentInspectionId !== inspectionId) return;
    for (const [key, value] of Object.entries(payload)) {
      const control = detailFields()[key];
      if (control.value === value) {
        setNativeValue(control, String(result[key] ?? ''));
        fieldBaselines.set(control, control.value);
      }
    }
    refreshPanelLabels(result);
    inspectionName.textContent = result.name;
    inspectionMessage.textContent = 'Inspection details saved.';
    await loadInspections();
  }

  async function persistAcceptedPoints(rows) {
    if (!currentInspectionId || !currentPointListId) {
      return { error: 'No inspection or Points List selected.' };
    }
    const changes = [];
    for (const row of rows) {
      const point = inspectionPoints.find((item) => String(item.id) === row.id);
      const baseline = point?.serverValues || {};
      const change = { id: row.id };
      const expected = {};
      for (const key of ['text', 'address', 'location', 'event_date']) {
        if (String(row[key] ?? '') === String(baseline[key] ?? '')) continue;
        if (key === 'event_date' && baseline.event_date && !row.event_date) {
          return { error: 'Use Clear Signals to explicitly clear accepted test results.' };
        }
        change[key] = row[key];
        expected[key] = baseline[key] ?? '';
      }
      if (Object.keys(change).length > 1) changes.push({...change, expected});
    }
    const response = await fetch(`/api/inspections/${currentInspectionId}/accepted-points/save`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        point_list_id: currentPointListId,
        rows: changes,
      }),
    });
    const result = await response.json();
    if (!response.ok || result.error) {
      return { error: result.error || result.detail || 'Saving accepted points failed.' };
    }
    return { result };
  }

  async function openInspection(inspectionId, pointListId = null) {
    loadingInspection++;
    viewVersion++;
    try { return await fetchAndOpenInspection(inspectionId, pointListId, ++navigationId); }
    finally { loadingInspection--; }
  }

  async function fetchAndOpenInspection(inspectionId, pointListId, requestId) {
    if (!inspectionId) {
      return;
    }
    const query = pointListId ? `?point_list_id=${encodeURIComponent(pointListId)}` : '';
    const response = await fetch(`/api/inspections/${inspectionId}${query}`);
    const inspection = await response.json();
    if (requestId !== navigationId) return;
    if (!response.ok || inspection.error) {
      inspectionMessage.textContent = inspection.error || inspection.detail || 'Loading the inspection failed.';
      if (currentScreen === 'home') homeMessage.textContent = inspectionMessage.textContent;
      return;
    }
    pendingEventDates = new Map();
    showMissingOnly = false;
    tableEditable = false;
    syncTableEditButtons();
    const switchingInspection = currentInspectionId !== inspection.id;
    if (switchingInspection) {
      selectedNfpaForm = '';
      activateInspectionTab('points-events-section');
    }
    currentInspectionId = inspection.id;
    await loadNfpaForms();
    if (requestId !== navigationId) return;
    inspectionName.textContent = inspection.name;
    refreshPanelLabels(inspection);
    renderPanels(inspection.panels || [], switchingInspection);
    panelMessage.textContent = '';
    savedInspectionReasons = inspection.reasons;
    renderInspectionReasons(pendingReasonsSave?.id === inspection.id ? pendingReasonsSave.after : savedInspectionReasons);
    reasonsMessage.textContent = pendingReasonsSave?.id === inspection.id ? 'Saving…' : '';
    savedInspectionStatus = inspection.workflow_status;
    inspectionStatus.value = pendingStatusSave?.id === inspection.id ? pendingStatusSave.after : savedInspectionStatus;
    inspectionStatus.disabled = pendingStatusSave?.id === inspection.id;
    inspectionStatusMessage.textContent = inspectionStatus.disabled ? 'Saving…' : '';
    currentPointListId = inspection.selected_point_list_id || null;
    suppressInspectionDetailsSave = true;
    for (const [key, control] of Object.entries(detailFields())) {
      const value = key.endsWith('_date') ? asDateInputValue(inspection[key]) : String(inspection[key] ?? '');
      setNativeValue(control, value);
    }
    suppressInspectionDetailsSave = false;
    renderInspectionPointListSelector(inspection.point_lists || [], inspection.selected_point_list_id || null);
    renderAcceptedPoints(inspection.accepted_points || []);
    syncMissingToggleLabel();
    const uploaded = (inspection.event_history_files || []).join(', ');
    inspectionMessage.textContent = uploaded ? `Event History uploads: ${uploaded}` : '';
    await loadInspectionChecklist(inspection.id);
    if (requestId !== navigationId) return;
    rememberControls(inspectionScreen);
    rememberResponse('inspection-point-lists', inspection.point_lists || []);
    rememberResponse('event-history-files', inspection.event_history_files || []);
    showScreen('inspection');
  }

  function buildUploadSignature(uploads) {
    return uploads.map((upload) => {
      const file = upload.file;
      return [
        upload.category || '',
        file?.name || '',
        file?.size || 0,
        file?.lastModified || 0,
      ].join('::');
    }).join('||');
  }

  function renderRows(rows) {
    body.replaceChildren();
    for (const item of rows) {
      const row = document.createElement('tr');
      row.className = item.accepted ? 'accepted-row' : 'review-row';
      row.dataset.address = item.address ?? '';
      row.dataset.sourceRow = item.source_row;
      row.dataset.reason = item.reason ?? '';
      const point = document.createElement('td');
      point.textContent = item.address ?? '';
      const descriptionCell = document.createElement('td');
      const description = document.createElement('input');
      description.className = 'review-description';
      description.value = item.text ?? '';
      descriptionCell.append(description);
      const statusCell = document.createElement('td');
      const status = document.createElement('button');
      status.type = 'button';
      status.className = `review-status status-toggle ${item.accepted ? 'accepted' : 'review'}`;
      status.textContent = item.accepted ? 'Accepted' : 'Review';
      status.dataset.accepted = String(Boolean(item.accepted));
      status.addEventListener('click', () => {
        const accepted = status.dataset.accepted !== 'true';
        status.dataset.accepted = String(accepted);
        status.textContent = accepted ? 'Accepted' : 'Review';
        status.classList.toggle('accepted', accepted);
        status.classList.toggle('review', !accepted);
        row.classList.toggle('accepted-row', accepted);
        row.classList.toggle('review-row', !accepted);
      });
      statusCell.append(status);
      row.append(point, descriptionCell, statusCell);
      body.append(row);
    }
  }

  function rowDecisions(rows, sourceFilename) {
    return rows.map((item) => ({
      source_row: item.source_row,
      address: item.address ?? null,
      text: item.text ?? '',
      accepted: item.accepted === true,
      deleted: item.deleted === true,
      reason: item.reason || 'technician review',
      source_filename: sourceFilename || '',
    }));
  }

  function renderedRows() {
    return [...body.querySelectorAll('tr')].map((row) => ({
      source_row: Number(row.dataset.sourceRow),
      address: row.dataset.address ? Number(row.dataset.address) : null,
      text: row.querySelector('.review-description').value,
      accepted: row.querySelector('.review-status').dataset.accepted === 'true',
      reason: row.dataset.reason || 'technician review',
    }));
  }

  function persistSelectedList() {
    const index = selectedListIndex;
    if (!previewLists[index]) return;
    previewLists[index].rows = renderedRows();
    previewLists[index].accepted = previewLists[index].rows.filter((item) => item.accepted).length;
    previewLists[index].rejected = previewLists[index].rows.filter((item) => !item.accepted).length;
  }

  function renderList(index) {
    if (renderedListIndex !== null && previewLists[renderedListIndex]) {
      selectedListIndex = renderedListIndex;
      persistSelectedList();
    }
    const selected = previewLists[index];
    if (!selected) return;
    selectedListIndex = index;
    summary.textContent = `${formatPointListLabel(selected)} — Accepted: ${selected.accepted} | Needs review: ${selected.rejected}`;
    renderRows(selected.rows);
    renderedListIndex = index;
  }

  closePreviewButton?.addEventListener('click', () => modal.classList.remove('open'));

  loginForm?.addEventListener('submit', async (event) => {
    event.preventDefault();
    loginMessage.textContent = 'Signing in...';
    const response = await fetch('/api/auth/login', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        username: loginEmail?.value || '',
        password: loginPassword?.value || '',
      }),
    });
    const result = await response.json();
    if (!response.ok || result.error) {
      loginMessage.textContent = result.error || result.detail || 'Login failed.';
      return;
    }
    currentUser = result.user;
    updateUserChrome();
    if (currentUser.force_password_reset) {
      loginMessage.textContent = 'Password reset is required before continuing.';
      passwordResetForm?.classList.remove('hidden');
      loginForm?.classList.add('hidden');
      return;
    }
    await loadInspections();
    if (expiredView && expiredView.userId === currentUser.id) showScreen(expiredView.screen);
    else {currentInspectionId = null; showScreen('home');}
    expiredView = null;
    loginMessage.textContent = '';
    loginForm.reset();
  });

  passwordResetForm?.addEventListener('submit', async (event) => {
    event.preventDefault();
    if (resetNewPassword.value !== resetConfirmPassword.value) {
      loginMessage.textContent = 'New passwords must match.';
      return;
    }
    loginMessage.textContent = 'Resetting password...';
    const response = await fetch('/api/auth/reset-password', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        new_password: resetNewPassword?.value || '',
      }),
    });
    const result = await response.json();
    if (!response.ok || result.error) {
      loginMessage.textContent = result.error || result.detail || 'Password reset failed.';
      return;
    }
    currentUser = result.user;
    updateUserChrome();
    passwordResetForm.classList.add('hidden');
    loginForm?.classList.remove('hidden');
    passwordResetForm.reset();
    loginForm.reset();
    await loadInspections();
    showScreen('home');
    loginMessage.textContent = 'Password reset complete. Signed in.';
  });

  logoutMenuOption?.addEventListener('click', async () => {
    avatarMenu?.classList.add('hidden');
    await fetch('/api/auth/logout', { method: 'POST' });
    currentUser = null;
    updateUserChrome();
    homeMessage.textContent = '';
    inspectionMessage.textContent = '';
    adminMessage.textContent = '';
    passwordResetForm?.classList.add('hidden');
    loginForm?.classList.remove('hidden');
    showScreen('login');
  });

  adminMenuOption?.addEventListener('click', async () => {
    avatarMenu?.classList.add('hidden');
    await openAdminScreen();
  });

  openAdminAddUserButton?.addEventListener('click', () => {
    openAdminAddUserModal();
  });

  closeAdminAddUserButton?.addEventListener('click', () => {
    closeAdminAddUserModal();
  });

  cancelAdminAddUserButton?.addEventListener('click', () => {
    closeAdminAddUserModal();
  });

  adminAddUserForm?.addEventListener('submit', async (event) => {
    event.preventDefault();
    adminMessage.textContent = 'Creating user...';
    const response = await fetch('/api/admin/users', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        username: adminAddUserId?.value || '',
        email: adminAddUserEmail?.value || '',
      }),
    });
    const result = await response.json();
    if (!response.ok || result.error) {
      adminAddUserMessage.textContent = result.error || result.detail || 'User creation failed.';
      return;
    }
    adminAddUserForm.reset();
    closeAdminAddUserModal();
    adminMessage.textContent = `Created ${result.user?.username || 'user'} using current global admin settings.`;
    await loadAdminUsers();
  });

  adminAddUserModal?.addEventListener('click', (event) => {
    if (event.target === adminAddUserModal) {
      closeAdminAddUserModal();
    }
  });

  saveAdminSettingsButton?.addEventListener('click', async () => {
    await saveAdminSettings();
  });

  avatarButton?.addEventListener('click', (event) => {
    event.preventDefault();
    avatarMenu?.classList.toggle('hidden');
  });

  inspectionMenuButton?.addEventListener('click', (event) => {
    event.preventDefault();
    inspectionMenu?.classList.toggle('hidden');
  });

  homeMenuWrap?.addEventListener('click', (event) => {
    if (event.target.closest('button')) homeMenuWrap.open = false;
  });
  document.addEventListener('keydown', (event) => {
    if (event.key === 'Escape' && homeMenuWrap?.open) {
      homeMenuWrap.open = false;
      homeMenuButton.focus();
    }
  });
  document.addEventListener('click', (event) => {
    if (!(event.target instanceof Node)) {
      return;
    }
    if (avatarWrap && !avatarWrap.contains(event.target)) {
      avatarMenu?.classList.add('hidden');
    }
    if (homeMenuWrap && !homeMenuWrap.contains(event.target)) {
      homeMenuWrap.open = false;
    }
    if (inspectionMenuWrap && !inspectionMenuWrap.contains(event.target)) {
      closeInspectionMenu();
    }
  });

  startCreateButton?.addEventListener('click', async () => {
    if (startCreateButton.disabled) return;
    startCreateButton.disabled = true;
    let fields;
    try {
      const response = await fetch('/api/inspections/field-definitions');
      const result = await response.json();
      if (!response.ok) throw new Error(taskError(result, 'Unable to load Store Data fields.'));
      fields = result.fields;
    } catch (error) { homeMessage.textContent = error.message; return; }
    finally { startCreateButton.disabled = false; }
    newInspectionForm.reset();
    const today = new Date();
    const localDate = `${today.getFullYear()}-${String(today.getMonth() + 1).padStart(2, '0')}-${String(today.getDate()).padStart(2, '0')}`;
    applyNativeFieldDefinitions(fields, true);
    for (const field of fields) {
      const key = field.native_field;
      const control = newInspectionForm.elements[key];
      if (field.default_value) setNativeValue(control, field.default_value);
      else if (key === 'store_type' && field.input_type === 'dropdown') control.value = field.options[0];
      else if (key === 'store_type' && field.input_type === 'textbox') control.value = 'Walmart - Supercenter';
      else if (field.input_type === 'date' && ['start_date', 'completion_date'].includes(key)) control.value = localDate;
    }
    newInspectionMessage.textContent = '';
    newInspectionModal.classList.add('open');
    const storeNumber = newInspectionForm.elements.store_number;
    (storeNumber.type === 'hidden' ? storeNumber.nextElementSibling.querySelector('input') : storeNumber).focus();
  });

  document.querySelector('#delete-open-inspection')?.addEventListener('click', async () => {
    closeInspectionMenu();
    await loadInspections();
    openDeleteInspectionModal(currentInspectionId);
  });

  deleteInspectionButton?.addEventListener('click', () => {
    openDeleteInspectionModal();
  });

  closeDeleteInspectionButton?.addEventListener('click', closeDeleteInspectionModal);
  cancelDeleteInspectionButton?.addEventListener('click', closeDeleteInspectionModal);

  confirmDeleteInspectionButton?.addEventListener('click', async () => {
    const selectedId = deleteInspectionSelector?.value || '';
    if (!selectedId) {
      homeMessage.textContent = 'Choose an inspection to delete.';
      return;
    }
    const selected = inspectionOptions.find((item) => item.id === selectedId);
    const label = selected ? formatInspectionLabel(selected) : selectedId;
    const confirmed = window.confirm(`Delete this inspection?\n\n${label}\n\nIt will be removed from the inspection list. Source files and review decisions are retained for audit.\n\nClick OK to confirm or Cancel to keep it.`);
    if (!confirmed) {
      return;
    }

    const response = await fetch(`/api/inspections/${selectedId}`, { method: 'DELETE' });
    const result = await response.json();
    if (!response.ok || result.error) {
      homeMessage.textContent = result.error || result.detail || 'Inspection delete failed.';
      return;
    }

    if (currentInspectionId === selectedId) {
      currentInspectionId = null;
      currentPointListId = null;
      pendingEventDates = new Map();
      showScreen('home');
    }

    closeDeleteInspectionModal();
    await loadInspections();
    showScreen('home');
    homeMessage.textContent = 'Inspection deleted.';
  });

  cancelPointsUpload?.addEventListener('click', async () => {
    if (currentInspectionId) {
      await openInspection(currentInspectionId, currentPointListId);
      return;
    }
    await loadInspections();
    showScreen('home');
  });

  homeLink.addEventListener('click', async (event) => {
    if (currentScreen === 'login' || !currentUser || event.ctrlKey || event.metaKey || event.shiftKey) return;
    event.preventDefault();
    // A pending inspection load must not take the user back after Home.
    showScreen('home');
    await loadInspections();
  });

  refreshInspectionsButton?.addEventListener('click', async () => {
    await loadInspections();
  });

  inspectionMenuDeletePointListOption?.addEventListener('click', async () => {
    activateInspectionTab('points-events-section');
    closeInspectionMenu();
    if (!currentInspectionId) {
      inspectionMessage.textContent = 'No inspection selected.';
      return;
    }
    if (!currentPointListId) {
      inspectionMessage.textContent = 'No Points List selected to delete.';
      return;
    }

    const selectedLabel = inspectionPointListSelector?.selectedOptions?.[0]?.textContent || 'selected list';
    const confirmed = window.confirm(`Delete this Points List?\n\n${selectedLabel}\n\nClick OK to confirm.`);
    if (!confirmed) {
      return;
    }

    const response = await fetch(`/api/inspections/${currentInspectionId}/point-lists/${currentPointListId}`, {
      method: 'DELETE',
    });
    const result = await response.json();
    if (!response.ok || result.error) {
      inspectionMessage.textContent = result.error || result.detail || 'Deleting Points List failed.';
      return;
    }

    await openInspection(currentInspectionId);
    inspectionMessage.textContent = 'Points List deleted.';
  });

  inspectionPointListSelector?.addEventListener('change', async () => {
    if (!currentInspectionId) {
      return;
    }
    pendingEventDates = new Map();
    currentPointListId = inspectionPointListSelector.value || null;
    await openInspection(currentInspectionId, currentPointListId);
  });

  previewButton.addEventListener('click', async (event) => {
    event.preventDefault();
    event.stopImmediatePropagation();
    if (!form.reportValidity()) {
      message.textContent = 'Select Security Panel Type and upload a file before previewing.';
      return;
    }
    const pointListRows = [...(lists?.querySelectorAll('.point-list') || [])];
    const uploads = pointListRows.map((row) => ({
      category: row.querySelector('select')?.value || '',
      file: row.querySelector('input[type=file]')?.files?.[0],
    }));
    if (!uploads.length || uploads.some((item) => !item.file || !item.category)) {
      message.textContent = 'Choose an XLSX file and panel for each Points List first.';
      return;
    }
    const signature = buildUploadSignature(uploads);
    if (previewLists.length && previewInputSignature === signature) {
      if (renderedListIndex !== null && previewLists[renderedListIndex]) {
        selectedListIndex = renderedListIndex;
        persistSelectedList();
      }
      listSelector.replaceChildren();
      for (const [index, item] of previewLists.entries()) {
        const option = new Option(formatPointListLabel(item), String(index));
        listSelector.add(option);
      }
      listSelector.hidden = previewLists.length < 2;
      renderList(Math.min(selectedListIndex, previewLists.length - 1));
      listSelector.value = String(selectedListIndex);
      modal.classList.add('open');
      message.textContent = 'Loaded saved preview decisions.';
      return;
    }
    message.textContent = 'Analyzing...';
    const data = new FormData();
    for (const upload of uploads) {
      data.append('points_files', upload.file);
      data.append('point_list_categories', upload.category);
    }
    const response = await fetch('/api/point-lists/preview', { method: 'POST', body: data });
    const result = await response.json();
    if (!response.ok || result.error) { message.textContent = taskError(result, 'Preview failed. Sign in again if your session expired.'); return; }
    previewLists = result.lists || [{
      filename: result.filename,
      category: '',
      accepted: result.accepted,
      rejected: result.rejected,
      rows: result.rows,
    }];
    previewInputSignature = signature;
    renderedListIndex = null;
    selectedListIndex = 0;
    listSelector.replaceChildren();
    for (const [index, item] of previewLists.entries()) {
      const option = new Option(formatPointListLabel(item), String(index));
      listSelector.add(option);
    }
    listSelector.hidden = previewLists.length < 2;
    renderList(0);
    modal.classList.add('open');
    message.textContent = '';
  }, true);

  listSelector?.addEventListener('change', () => renderList(Number(listSelector.value)));

  function deleteReviewRows(event) {
    event.preventDefault();
    event.stopImmediatePropagation();
    for (const row of [...body.querySelectorAll('tr')]) {
      if (row.querySelector('.review-status').dataset.accepted !== 'true') {
        const selected = previewLists[selectedListIndex];
        (selected.deletedRows ||= []).push({source_row: Number(row.dataset.sourceRow), address: row.dataset.address ? Number(row.dataset.address) : null, text: row.querySelector('.review-description').value, accepted: false, deleted: true, reason: 'Deleted during review'});
        row.remove();
      }
    }
  }

  async function saveReviewDecisions(event) {
    event.preventDefault();
    event.stopImmediatePropagation();
    if (!previewLists.length) {
      message.textContent = 'Preview at least one Points List before saving decisions.';
      return;
    }
    persistSelectedList();
    const selected = previewLists[selectedListIndex];
    if (!selected) {
      message.textContent = 'No Points List is selected to save.';
      return;
    }
    if ((selected.rows || []).some((row) => row.accepted === false)) {
      message.textContent = 'Delete all Review rows or mark them Accepted before saving decisions.';
      return;
    }
    const selectedDecisions = rowDecisions([...selected.rows, ...(selected.deletedRows || [])], selected.filename);
    decisionField.value = JSON.stringify(selectedDecisions);
    const added = await addPointsListToInspection();
    if (!added) {
      return;
    }
    message.textContent = `Saved review decisions for ${selected.filename}.`;
  }

  for (const button of deleteButtons) {
    button.addEventListener('click', deleteReviewRows, true);
  }
  for (const button of saveButtons) {
    button.addEventListener('click', saveReviewDecisions, true);
  }

  form.addEventListener('submit', async (event) => {
    event.preventDefault();
    message.textContent = 'Use Preview Points List and Save Decisions to add the Points List to this inspection.';
  });

  const eventUploadReview = document.querySelector('#event-upload-review');
  let eventUploadCandidate = null;
  function pendingResultsCandidate() {
    return {inspectionId: currentInspectionId, pointListId: currentPointListId,
      matches: [...pendingEventDates].map(([point, timestamp]) => ({point, timestamp}))};
  }
  function syncEventResultActions() {
    document.querySelector('#event-results-actions').hidden = !pendingEventDates.size;
  }
  eventUploadReview.addEventListener('cancel', event => event.preventDefault());
  for (const action of ['keep', 'clear', 'reject']) {
    document.querySelector('#event-upload-' + action).addEventListener('click', async () => {
      const candidate = eventUploadCandidate;
      if (!candidate) return;
      if (action === 'clear' && !window.confirm('Clear all accepted and pending times for this Points List and use this upload? Previous times remain in the audit history.')) return;
      const status = document.querySelector('#event-upload-message');
      const buttons = [...eventUploadReview.querySelectorAll('button')];
      buttons.forEach(button => {button.disabled = true;});
      status.textContent = 'Applying your choice…';
      try {
        const response = await fetch(`/api/inspections/${candidate.inspectionId}/event-history/${candidate.upload_id}/review`, {
          method: 'POST', headers: {'Content-Type': 'application/json'},
          body: JSON.stringify({point_list_id: candidate.point_list_id, action, confirmed: action === 'clear'})
        });
        const result = await response.json();
        if (!response.ok || result.error) throw new Error(result.error || result.detail || 'Unable to review upload.');
        eventUploadCandidate = null;
        eventUploadReview.close();
        if (currentInspectionId === candidate.inspectionId && currentPointListId === candidate.point_list_id) {
          if (action !== 'reject') {
            if (action === 'clear') {
              for (const point of inspectionPoints) {
                point.event_date = '';
                point.editableEventDate = '';
                if (point.serverValues) point.serverValues.event_date = '';
              }
            }
            pendingEventDates = new Map((result.pending_matches || []).map(match => [Number(match.point), match.timestamp]));
            for (const status of result.device_statuses || []) {
              const point = inspectionPoints.find(item => item.id === status.id);
              if (point) Object.assign(point, status);
            }
            renderVisibleAcceptedPoints();
          }
          inspectionMessage.textContent = action === 'reject' ? 'Upload canceled. Existing times are unchanged.'
            : action === 'clear' ? 'Previous times cleared. Review the pending times.'
            : 'Existing accepted times retained. Review the pending times.';
          if (action !== 'reject') activateInspectionTab('points-events-section');
        }
      } catch (error) { status.textContent = error.message; }
      finally { buttons.forEach(button => {button.disabled = false;}); }
    });
  }

  async function uploadSelectedEventHistory() {
    if (!currentInspectionId) {
      inspectionMessage.textContent = 'No inspection selected.';
      return;
    }
    if (!currentPointListId) {
      inspectionMessage.textContent = 'Select a Points List first.';
      return;
    }
    const file = eventFile?.files?.[0];
    if (!file) {
      inspectionMessage.textContent = 'Choose an Event History file first.';
      return;
    }
    inspectionMessage.textContent = 'Uploading Event History...';
    setInspectionBusy(true, 'Uploading and matching event history...');
    const data = new FormData();
    data.append('point_list_id', currentPointListId);
    data.append('event_file', file);
    data.append('review_required', 'true');
    const uploadInspectionId = currentInspectionId;
    try {
      const response = await fetch(`/api/inspections/${currentInspectionId}/event-history`, {
        method: 'POST',
        body: data,
      });
      const result = await response.json();
      if (!response.ok || result.error) {
        inspectionMessage.textContent = result.error || result.detail || 'Event History upload failed.';
        return;
      }

      eventHistoryForm.reset();
      setEventFileName();
      eventUploadCandidate = {...result, inspectionId: uploadInspectionId};
      document.querySelector('#event-upload-filename').textContent = result.filename;
      document.querySelector('#event-upload-matched').textContent = result.matched_points;
      document.querySelector('#event-upload-accepted').textContent = result.accepted_times;
      document.querySelector('#event-upload-pending').textContent = result.pending_times;
      document.querySelector('#event-upload-message').textContent = '';
      eventUploadReview.showModal();
      inspectionMessage.textContent = 'Choose how to handle the uploaded events.';
    } catch (error) {
      inspectionMessage.textContent = 'Event History upload failed: ' + error.message;
    } finally {
      setInspectionBusy(false);
    }
  }

  eventHistoryForm?.addEventListener('submit', async (event) => {
    event.preventDefault();
    await uploadSelectedEventHistory();
  });

  chooseEventFileButton?.addEventListener('click', () => {
    eventFile?.click();
  });

  eventFile?.addEventListener('change', async () => {
    setEventFileName();
    if (!eventFile?.files?.length) {
      return;
    }
    await uploadSelectedEventHistory();
  });

  inspectionMenuToggleMissingOption?.addEventListener('click', () => {
    activateInspectionTab('points-events-section');
    closeInspectionMenu();
    showMissingOnly = !showMissingOnly;
    syncMissingToggleLabel();
    renderVisibleAcceptedPoints();
  });

  editTableButton?.addEventListener('click', () => {
    tableEditable = true;
    syncTableEditButtons();
    renderVisibleAcceptedPoints();
  });

  saveTableButton?.addEventListener('click', async () => {
    if (!currentInspectionId) {
      inspectionMessage.textContent = 'No inspection selected.';
      return;
    }
    if (!currentPointListId) {
      inspectionMessage.textContent = 'Select a Points List first.';
      return;
    }

    const rows = (inspectionPoints || []).map((point) => ({
      id: String(point.id ?? ''),
      text: String(point.editableText ?? point.text ?? '').trim(),
      address: String(point.editableAddress ?? point.address ?? '').trim(),
      location: String(point.location ?? '').trim(),
      event_date: String(point.editableEventDate ?? point.event_date ?? '').trim(),
    }));

    inspectionMessage.textContent = 'Saving accepted points...';
    const persisted = await persistAcceptedPoints(rows);
    if (persisted.error) {
      inspectionMessage.textContent = persisted.error;
      return;
    }

    tableEditable = false;
    syncTableEditButtons();
    await openInspection(currentInspectionId, currentPointListId);
    inspectionMessage.textContent = `Accepted Points saved (${persisted.result.updated_rows} rows).`;
  });

  document.querySelector('#reject-event-dates').addEventListener('click', async (event) => {
    if (!currentInspectionId || !currentPointListId) {
      inspectionMessage.textContent = 'Select a Points List first.';
      return;
    }
    if (!pendingEventDates.size) {
      inspectionMessage.textContent = 'No pending signals to reject.';
      return;
    }
    const {inspectionId, pointListId, matches} = pendingResultsCandidate();
    const buttons = [...document.querySelectorAll('#event-results-actions button')];
    buttons.forEach(button => { button.disabled = true; });
    inspectionMessage.textContent = 'Rejecting pending times…';
    try {
      const response = await fetch(`/api/inspections/${inspectionId}/event-dates/reject`, {
        method: 'POST', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ point_list_id: pointListId, matches, confirmed: true }),
      });
      const result = await response.json();
      if (!response.ok || result.error) throw new Error(result.error || result.detail || 'Rejecting signals failed.');
      if (currentInspectionId === inspectionId && currentPointListId === pointListId) {
        viewVersion++;
        pendingEventDates = new Map((result.pending_matches || []).map(match => [Number(match.point), match.timestamp]));
        for (const status of result.device_statuses || []) {
          const point = inspectionPoints.find(item => item.id === status.id);
          if (point) Object.assign(point, status);
        }
        renderVisibleAcceptedPoints();
        inspectionMessage.textContent = `Rejected ${result.rejected} pending signals. Accepted results are unchanged.`;
        syncEventResultActions();
      }
    } catch (error) {
      inspectionMessage.textContent = error.message;
    } finally { buttons.forEach(button => { button.disabled = false; }); }
  });

  saveEventDatesButton?.addEventListener('click', async () => {
    if (!currentInspectionId) {
      inspectionMessage.textContent = 'No inspection selected.';
      return;
    }
    if (!currentPointListId) {
      inspectionMessage.textContent = 'Select a Points List first.';
      return;
    }
    if (!pendingEventDates.size) {
      inspectionMessage.textContent = 'No pending dates to accept.';
      return;
    }
    const candidate = pendingResultsCandidate();
    const buttons = [...document.querySelectorAll('#event-results-actions button')];
    buttons.forEach(button => { button.disabled = true; });
    inspectionMessage.textContent = 'Accepting matched results…';
    try {
      const result = await savePendingEventMatches(candidate);
      if (result.error) throw new Error(result.error);
      await openInspection(candidate.inspectionId, candidate.pointListId);
      syncEventResultActions();
      inspectionMessage.textContent = `Saved ${result.saved} new dates. Ignored existing: ${result.ignoredExisting}.`;
    } catch (error) { inspectionMessage.textContent = error.message; }
    finally { buttons.forEach(button => { button.disabled = false; }); }
  });

  saveAllInspectionButton?.addEventListener('click', async () => {
    await saveAllInspectionChanges();
  });

  inspectionMenuClearDatesOption?.addEventListener('click', async () => {
    activateInspectionTab('points-events-section');
    closeInspectionMenu();
    if (!currentInspectionId) {
      inspectionMessage.textContent = 'No inspection selected.';
      return;
    }
    if (!currentPointListId) {
      inspectionMessage.textContent = 'Select a Points List first.';
      return;
    }
    if (!window.confirm('Clear all accepted test results and Device Type highlights for this Points List? Previous results will remain in the audit history.')) return;
    inspectionMessage.textContent = 'Clearing signals...';
    const response = await fetch(`/api/inspections/${currentInspectionId}/event-dates/clear`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ point_list_id: currentPointListId, confirmed: true }),
    });
    const result = await response.json();
    if (!response.ok || result.error) {
      inspectionMessage.textContent = result.error || result.detail || 'Clearing signals failed.';
      return;
    }
    pendingEventDates = new Map();
    await openInspection(currentInspectionId, currentPointListId);
    inspectionMessage.textContent = `Cleared signals (${result.cleared} saved dates) and Device Type highlights.`;
  });

  inspectionMenuEditNfpaOption?.addEventListener('click', async () => {
    closeInspectionMenu();
    await openNfpaDraftModal();
  });

  closeNfpaDraftButton?.addEventListener('click', () => {
    closeNfpaDraftModal();
  });

  cancelNfpaDraftButton?.addEventListener('click', () => {
    closeNfpaDraftModal();
  });

  nfpaDraftModal?.addEventListener('click', (event) => {
    if (event.target === nfpaDraftModal) {
      closeNfpaDraftModal();
    }
  });

  saveNfpaDraftButton?.addEventListener('click', async () => {
    await savePdfTemplateDraft();
  });

  pdfTemplateKeySelect?.addEventListener('change', async () => {
    activePdfTemplateKey = (pdfTemplateKeySelect.value || 'nfpa72').trim() || 'nfpa72';
    if (!nfpaDraftModal?.classList.contains('open')) {
      return;
    }
    nfpaDraftMessage.textContent = 'Loading selected template...';
    const loaded = await loadPdfTemplateDraft();
    if (loaded.error) {
      nfpaDraftMessage.textContent = loaded.error;
      return;
    }
    nfpaDraftMessage.textContent = loaded.payload?.updated_at
      ? `Loaded saved draft. Last update: ${loaded.payload.updated_at}`
      : 'Template loaded. Edit fields and click Save.';
  });

  refreshPdfTemplateButton?.addEventListener('click', async () => {
    if (!nfpaDraftModal?.classList.contains('open')) {
      return;
    }
    nfpaDraftMessage.textContent = 'Reloading template...';
    const loaded = await loadPdfTemplateDraft();
    if (loaded.error) {
      nfpaDraftMessage.textContent = loaded.error;
      return;
    }
    nfpaDraftMessage.textContent = 'Template reloaded.';
  });

  downloadNfpaDraftButton?.addEventListener('click', async () => {
    if (!currentInspectionId) {
      nfpaDraftMessage.textContent = 'No inspection selected.';
      return;
    }
    const didSave = await savePdfTemplateDraft();
    if (!didSave) {
      return;
    }
    nfpaDraftMessage.textContent = 'Downloading updated template...';
    const response = await fetch(`/api/inspections/${currentInspectionId}/pdf-templates/${encodeURIComponent(activePdfTemplateKey)}/download?nfpa_form_id=${encodeURIComponent(selectedNfpaForm)}`);
    const contentType = (response.headers.get('Content-Type') || '').toLowerCase();
    if (!response.ok || !contentType.includes('application/pdf')) {
      let details = 'NFPA template download failed.';
      try {
        const errorResult = await response.json();
        details = errorResult.error || errorResult.detail || details;
      } catch {
        details = `NFPA template download failed (${response.status}).`;
      }
      nfpaDraftMessage.textContent = details;
      return;
    }

    const blob = await response.blob();
    const disposition = response.headers.get('Content-Disposition') || '';
    const match = disposition.match(/filename="?([^\"]+)"?/i);
    const filename = match ? match[1] : 'NFPA72_template.pdf';
    try {
      const outcome = await savePdfWithDialog(blob, filename);
      nfpaDraftMessage.textContent = outcome === 'saved'
        ? `Template PDF saved: ${filename}`
        : `Template PDF downloaded: ${filename}`;
    } catch (error) {
      nfpaDraftMessage.textContent = `Template PDF save failed: ${error?.message || 'unknown error'}`;
    }
  });

  document.querySelector('#download-initiating-pdf')?.addEventListener('click', async () => {
    closeInspectionMenu();
    const downloadMessage = document.querySelector('#initiating-download-message');
    const button = document.querySelector('#download-selected-pdf');
    if (button.dataset.busy === 'true') return;
    button.dataset.busy = 'true';
    button.disabled = true;
    const report = (text) => {
      downloadMessage.textContent = text;
      inspectionMessage.textContent = text;
    };
    report('Preparing download...');
    try {
      if (!currentInspectionId) {
        report('No inspection selected.');
        return;
      }
      if (!currentPointListId) {
        report('Select a Points List first.');
        return;
      }
      const rows = (inspectionPoints || []).map((point) => ({
        id: String(point.id ?? ''),
        text: String(point.editableText ?? point.text ?? '').trim(),
        address: String(point.editableAddress ?? point.address ?? '').trim(),
        location: String(point.location ?? '').trim(),
        event_date: String(point.editableEventDate ?? point.event_date ?? '').trim(),
      }));

      const persisted = await persistAcceptedPoints(rows);
      if (persisted.error) {
        report(persisted.error);
        return;
      }

      report('Generating PDF...');

      const response = await fetch(`/api/inspections/${currentInspectionId}/export-pdf`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          point_list_id: currentPointListId,
          rows,
        }),
      });

      const contentType = (response.headers.get('Content-Type') || '').toLowerCase();

      if (!response.ok || !contentType.includes('application/pdf')) {
        let details = 'PDF export failed.';
        try {
          const errorResult = await response.json();
          details = errorResult.error || errorResult.detail || details;
        } catch {
          if (!response.ok) {
            details = `PDF export failed (${response.status}).`;
          } else {
            details = 'Export did not return a valid PDF file.';
          }
        }
        report(details);
        return;
      }

      const blob = await response.blob();
      if (!blob || blob.size <= 0) {
        report('Export returned an empty PDF payload.');
        return;
      }
      const isPdf = await blobLooksLikePdf(blob);
      if (!isPdf) {
        report('Export returned an invalid PDF payload.');
        return;
      }
      const disposition = response.headers.get('Content-Disposition') || '';
      const match = disposition.match(/filename="?([^\"]+)"?/i);
      const filename = match ? match[1] : 'initiating-devices.pdf';

      try {
        const outcome = await savePdfWithDialog(blob, filename);
        if (outcome === 'saved') {
          report(`PDF saved: ${filename} (${blob.size} bytes)`);
        } else {
          report(`PDF downloaded: ${filename} (${blob.size} bytes). Enable browser "Ask where to save" to always show Save As.`);
        }
      } catch (error) {
        if (error && error.name === 'AbortError') {
          report('Export canceled.');
          return;
        }
        const fallbackUrl = URL.createObjectURL(blob);
        const fallbackAnchor = document.createElement('a');
        fallbackAnchor.href = fallbackUrl;
        fallbackAnchor.download = filename;
        document.body.append(fallbackAnchor);
        fallbackAnchor.click();
        fallbackAnchor.remove();
        URL.revokeObjectURL(fallbackUrl);
        report(`Save As failed (${error?.message || 'unknown error'}). Downloaded ${filename} instead (${blob.size} bytes).`);
      }
    } catch (error) {
      report(`PDF download failed: ${error?.message || 'Connection interrupted'}. Please try again.`);
    } finally {
      delete button.dataset.busy;
      button.disabled = false;
    }
  });

  const nativeStoreFields = document.getElementById('store-data-fields');
  for (const eventName of ['change', 'focusout']) {
    nativeStoreFields.addEventListener(eventName, event => {
      const field = event.target.closest('[data-inspection-field]');
      if (field && event.target.id === detailFieldIds[field.dataset.inspectionField]) void saveInspectionDetails();
    });
  }

  async function bootstrap() {
    syncMissingToggleLabel();
    syncTableEditButtons();
    setEventFileName();
    const isAuthenticated = await ensureSession();
    if (!isAuthenticated) {
      return;
    }
    await loadInspections();
    showScreen('home');
  }

  bootstrap();
})();
