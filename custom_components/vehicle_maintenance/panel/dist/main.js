import { HaPanelBase, html, css } from "./vendor/ha-panel-base.js";

const CATEGORY_OPTIONS = [
  ["general", "General"],
  ["fluids", "Fluids"],
  ["filters", "Filters"],
  ["tires", "Tires"],
  ["ignition", "Ignition"],
  ["inspection", "Inspection"],
  ["brakes", "Brakes"],
  ["battery", "Battery"],
];

const ADHOC_CATEGORY_OPTIONS = ["", "general", "fluids", "filters", "tires", "ignition", "inspection", "brakes", "battery"];

class VehicleMaintenancePanel extends HaPanelBase {
  static properties = {
    _loaded: { state: true },
    _loading: { state: true },
    _error: { state: true },
    _vehicles: { state: true },
    _tasks: { state: true },
    _serviceHistory: { state: true },
    _gasPurchases: { state: true },
    _filter: { state: true },
    _vehicleForm: { state: true },
    _taskForm: { state: true },
    _completionForm: { state: true },
    _taskEditForm: { state: true },
    _historyForm: { state: true },
    _adhocForm: { state: true },
    _fuelForm: { state: true },
    _fuelEditForm: { state: true },
    _completionErrors: { state: true },
    _taskEditErrors: { state: true },
    _historyErrors: { state: true },
    _adhocErrors: { state: true },
    _fuelErrors: { state: true },
    _fuelEditErrors: { state: true },
  };

  static styles = [
    HaPanelBase.topbarStyles,
    css`
      :host {
        display: block;
        color: var(--primary-text-color);
      }
      .page {
        padding: 24px;
        max-width: 1400px;
        margin: 0 auto;
        overflow-x: clip;
      }
      .layout {
        display: grid;
        grid-template-columns: minmax(320px, 420px) 1fr;
        gap: 24px;
        align-items: start;
        margin-top: 16px;
      }
      .panel {
        background: var(--card-background-color);
        border-radius: 20px;
        box-shadow: var(--ha-card-box-shadow, 0 2px 6px rgba(0, 0, 0, 0.16));
        padding: 20px;
      }
      h1,
      h2 {
        margin: 0 0 12px;
      }
      h2 {
        font-size: 18px;
        margin-top: 18px;
      }
      p.intro {
        margin: 0 0 16px;
        color: var(--secondary-text-color);
        line-height: 1.5;
      }
      ul.vehicle-list {
        list-style: none;
        padding: 0;
        margin: 0 0 18px;
        display: grid;
        gap: 8px;
      }
      .vehicle-list li {
        display: flex;
        justify-content: space-between;
        align-items: center;
        gap: 12px;
        padding: 10px 12px;
        border-radius: 12px;
        background: color-mix(in srgb, var(--card-background-color) 88%, var(--primary-color) 12%);
      }
      .vehicle-main {
        display: grid;
        gap: 4px;
      }
      .vehicle-list li span {
        color: var(--secondary-text-color);
        font-family: monospace;
      }
      .field-grid {
        display: grid;
        gap: 12px;
      }
      .field-grid.two {
        grid-template-columns: 1fr 1fr;
      }
      label {
        display: grid;
        gap: 6px;
        font-size: 14px;
        font-weight: 600;
      }
      .helper {
        color: var(--secondary-text-color);
        font-size: 13px;
        line-height: 1.45;
        margin-bottom: 10px;
      }
      input,
      select,
      textarea {
        width: 100%;
        box-sizing: border-box;
        border: 1px solid var(--divider-color);
        border-radius: 12px;
        padding: 10px 12px;
        font: inherit;
        color: var(--primary-text-color);
        background: var(--secondary-background-color, var(--card-background-color));
      }
      textarea {
        min-height: 88px;
        resize: vertical;
      }
      .actions {
        display: grid;
        grid-template-columns: 1fr auto;
        gap: 12px;
        margin-top: 14px;
      }
      .dialog-backdrop {
        position: fixed;
        inset: 0;
        z-index: 20;
        display: flex;
        align-items: center;
        justify-content: center;
        padding: 24px;
        background: rgba(15, 23, 42, 0.48);
        backdrop-filter: blur(3px);
      }
      .dialog-card {
        width: min(720px, 100%);
        max-height: calc(100vh - 48px);
        overflow: auto;
        padding: 20px;
        border-radius: 20px;
        background: var(--card-background-color);
        box-shadow: 0 24px 60px rgba(15, 23, 42, 0.28);
        border: 1px solid color-mix(in srgb, var(--divider-color) 68%, white 32%);
      }
      .editor-header {
        display: flex;
        justify-content: space-between;
        align-items: start;
        gap: 12px;
        margin-bottom: 12px;
      }
      .editor-header h3 {
        margin: 0 0 4px;
        font-size: 16px;
      }
      .field-error {
        color: #c62828;
        font-size: 12px;
        font-weight: 600;
        line-height: 1.35;
      }
      button {
        border: 0;
        border-radius: 999px;
        padding: 12px 16px;
        font: inherit;
        font-weight: 700;
        cursor: pointer;
      }
      button.primary {
        background: var(--primary-color);
        color: white;
      }
      button.accent {
        background: var(--primary-color);
        color: white;
      }
      button.secondary {
        background: color-mix(in srgb, var(--card-background-color) 80%, var(--primary-text-color) 20%);
        color: var(--primary-text-color);
      }
      .table-toolbar {
        display: flex;
        justify-content: space-between;
        align-items: end;
        gap: 16px;
        margin-bottom: 16px;
      }
      .summary {
        color: var(--secondary-text-color);
        font-size: 14px;
      }
      .table-scroll {
        overflow-x: auto;
        -webkit-overflow-scrolling: touch;
      }
      .tasks-table {
        width: 100%;
        border-collapse: collapse;
        font-size: 14px;
        min-width: 700px;
      }
      .tasks-table th,
      .tasks-table td {
        text-align: left;
        padding: 10px 8px;
        border-bottom: 1px solid var(--divider-color);
        vertical-align: top;
      }
      .tasks-table th {
        color: var(--secondary-text-color);
        font-size: 12px;
        text-transform: uppercase;
        letter-spacing: 0.04em;
      }
      .subline {
        color: var(--secondary-text-color);
        margin-top: 2px;
      }
      .status {
        display: inline-block;
        border-radius: 999px;
        padding: 4px 10px;
        font-size: 12px;
        font-weight: 700;
      }
      .category-pill {
        display: inline-block;
        border-radius: 999px;
        padding: 4px 10px;
        font-size: 12px;
        font-weight: 700;
        background: rgba(var(--rgb-primary-color), 0.12);
        color: var(--primary-color);
      }
      .tag-fuel {
        font-size: 10px;
        padding: 1px 5px;
        border-radius: 999px;
        background: color-mix(in srgb, var(--warning-color, #f9a825) 15%, transparent);
        color: var(--warning-color, #f9a825);
        margin-left: 4px;
      }
      .tag-manual {
        font-size: 10px;
        padding: 1px 5px;
        border-radius: 999px;
        background: color-mix(in srgb, var(--primary-color) 15%, transparent);
        color: var(--primary-color);
        margin-left: 4px;
      }
      .status-due-now {
        background: rgba(198, 40, 40, 0.12);
        color: #c62828;
      }
      .status-due-soon {
        background: rgba(249, 168, 37, 0.14);
        color: #f9a825;
      }
      .status-tracked {
        background: rgba(46, 125, 50, 0.12);
        color: #2e7d32;
      }
      .actions-cell {
        white-space: nowrap;
      }
      button.mini {
        padding: 8px 10px;
        font-size: 12px;
        margin-right: 6px;
      }
      button.mini.primary {
        background: var(--primary-color);
      }
      button.mini.danger {
        background: #c62828;
        color: white;
      }
      .empty,
      .error {
        padding: 16px;
        border-radius: 16px;
        background: color-mix(in srgb, var(--card-background-color) 88%, var(--primary-color) 12%);
      }
      .error {
        background: rgba(198, 40, 40, 0.12);
        color: #c62828;
      }
      @media (max-width: 1100px) {
        .layout {
          grid-template-columns: 1fr;
        }
        .field-grid.two,
        .actions {
          grid-template-columns: 1fr;
        }
      }
      @media (max-width: 720px) {
        .table-toolbar,
        .vehicle-list li,
        .editor-header {
          flex-direction: column;
          align-items: stretch;
        }
      }
    `,
  ];

  constructor() {
    super();
    this._loaded = false;
    this._loading = false;
    this._error = "";
    this._vehicles = [];
    this._tasks = [];
    this._serviceHistory = [];
    this._gasPurchases = [];
    this._filter = "all";
    this._vehicleForm = {
      vehicle_id: "",
      name: "",
      odometer_source_type: "entity",
      odometer_entity: "",
      manual_odometer: "",
      due_soon_miles: 250,
    };
    this._taskForm = {
      vehicle_id: "",
      title: "",
      category: "general",
      icon: "",
      interval_miles: "",
      interval_months: "",
      interval_days: "",
      due_soon_miles: "",
      last_service_mileage: "",
      last_service_date: new Date().toISOString().slice(0, 10),
      notes: "",
    };
    this._completionForm = null;
    this._taskEditForm = null;
    this._historyForm = null;
    this._adhocForm = null;
    this._fuelForm = null;
    this._fuelEditForm = null;
    this._completionErrors = {};
    this._taskEditErrors = {};
    this._historyErrors = {};
    this._adhocErrors = {};
    this._fuelErrors = {};
    this._fuelEditErrors = {};
  }

  updated(changedProperties) {
    if (changedProperties.has("hass") && this.hass && !this._loaded && !this._loading) {
      this.loadData();
    }
  }

  async loadData() {
    if (!this.hass) return;
    this._loading = true;
    try {
      const result = await this.hass.callWS({ type: "vehicle_maintenance/get_dashboard" });
      this._vehicles = result.vehicles || [];
      this._tasks = result.tasks || [];
      this._serviceHistory = result.service_history || [];
      this._gasPurchases = result.gas_purchases || [];
      if (this._completionForm && !this._tasks.some((task) => task.task_id === this._completionForm.task_id)) {
        this._completionForm = null;
      }
      if (this._taskEditForm && !this._tasks.some((task) => task.task_id === this._taskEditForm.task_id)) {
        this._taskEditForm = null;
      }
      if (this._historyForm && !this._serviceHistory.some((record) => record.service_id === this._historyForm.service_id)) {
        this._historyForm = null;
      }
      if (!this._taskForm.vehicle_id && this._vehicles.length) {
        this._taskForm = { ...this._taskForm, vehicle_id: this._vehicles[0].vehicle_id };
      }
      this._loaded = true;
      this._error = "";
    } catch (err) {
      this._error = err?.message || String(err);
    } finally {
      this._loading = false;
    }
  }

  filteredTasks() {
    return this._tasks.filter((task) => this._filter === "all" || task.vehicle_id === this._filter);
  }

  filteredServiceHistory() {
    return this._serviceHistory.filter((record) => this._filter === "all" || record.vehicle_id === this._filter);
  }

  filteredGasPurchases() {
    const purchases = this._gasPurchases.filter((p) => this._filter === "all" || p.vehicle_id === this._filter);
    return purchases.slice().sort((a, b) => b.purchase_date.localeCompare(a.purchase_date));
  }

  goHome() {
    const destination = "/lovelace";
    if (this.hass && typeof this.hass.navigate === "function") {
      this.hass.navigate(destination);
      return;
    }
    window.location.assign(destination);
  }

  // ---------------------------------------------------------------------
  // Form field updates
  // ---------------------------------------------------------------------

  _onVehicleField(field, e) {
    this._vehicleForm = { ...this._vehicleForm, [field]: e.target.value };
  }

  _onTaskField(field, e) {
    this._taskForm = { ...this._taskForm, [field]: e.target.value };
  }

  _onCompletionField(field, e) {
    this._completionForm = { ...this._completionForm, [field]: e.target.value };
    if (this._completionErrors[field]) {
      const next = { ...this._completionErrors };
      delete next[field];
      this._completionErrors = next;
    }
  }

  _onHistoryField(field, e) {
    this._historyForm = { ...this._historyForm, [field]: e.target.value };
    if (this._historyErrors[field]) {
      const next = { ...this._historyErrors };
      delete next[field];
      this._historyErrors = next;
    }
  }

  _onTaskEditField(field, e) {
    this._taskEditForm = { ...this._taskEditForm, [field]: e.target.value };
    if (this._taskEditErrors[field]) {
      const next = { ...this._taskEditErrors };
      delete next[field];
      this._taskEditErrors = next;
    }
  }

  _onAdhocField(field, e) {
    this._adhocForm = { ...this._adhocForm, [field]: e.target.value };
    if (this._adhocErrors[field]) {
      const next = { ...this._adhocErrors };
      delete next[field];
      this._adhocErrors = next;
    }
  }

  _onFuelField(field, e) {
    this._fuelForm = { ...this._fuelForm, [field]: e.target.value };
    if (this._fuelErrors[field]) {
      const next = { ...this._fuelErrors };
      delete next[field];
      this._fuelErrors = next;
    }
  }

  _onFuelEditField(field, e) {
    this._fuelEditForm = { ...this._fuelEditForm, [field]: e.target.value };
    if (this._fuelEditErrors[field]) {
      const next = { ...this._fuelEditErrors };
      delete next[field];
      this._fuelEditErrors = next;
    }
  }

  resetVehicleForm() {
    this._vehicleForm = {
      vehicle_id: "",
      name: "",
      odometer_source_type: "entity",
      odometer_entity: "",
      manual_odometer: "",
      due_soon_miles: 250,
    };
  }

  resetTaskForm() {
    this._taskForm = {
      vehicle_id: this._vehicles[0]?.vehicle_id || "",
      title: "",
      category: "general",
      icon: "",
      interval_miles: "",
      interval_months: "",
      interval_days: "",
      due_soon_miles: "",
      last_service_mileage: "",
      last_service_date: new Date().toISOString().slice(0, 10),
      notes: "",
    };
  }

  // ---------------------------------------------------------------------
  // Dialog open/close
  // ---------------------------------------------------------------------

  openCompletionForm(taskId) {
    const task = this._tasks.find((item) => item.task_id === taskId);
    if (!task) return;
    this._historyForm = null;
    this._adhocForm = null;
    this._fuelForm = null;
    this._fuelEditForm = null;
    this._completionErrors = {};
    this._completionForm = {
      task_id: task.task_id,
      task_title: task.title,
      vehicle_name: task.vehicle_name,
      completed_mileage: task.current_mileage != null ? Math.round(task.current_mileage) : "",
      completed_date: new Date().toISOString().slice(0, 10),
      cost: "",
      notes: task.notes || "",
    };
  }

  closeCompletionForm() {
    this._completionForm = null;
    this._completionErrors = {};
  }

  openTaskEditForm(taskId) {
    const task = this._tasks.find((item) => item.task_id === taskId);
    if (!task) return;
    this._completionForm = null;
    this._historyForm = null;
    this._adhocForm = null;
    this._fuelForm = null;
    this._fuelEditForm = null;
    this._taskEditErrors = {};
    this._taskEditForm = {
      task_id: task.task_id,
      task_title: task.title,
      vehicle_name: task.vehicle_name,
      interval_miles: task.interval_miles ?? "",
      next_due_mileage: task.next_due_mileage ?? "",
      next_due_mileage_override: task.next_due_mileage_override != null ? Math.round(task.next_due_mileage_override) : "",
    };
  }

  closeTaskEditForm() {
    this._taskEditForm = null;
    this._taskEditErrors = {};
  }

  openHistoryForm(serviceId) {
    const record = this._serviceHistory.find((item) => item.service_id === serviceId);
    if (!record) return;
    this._completionForm = null;
    this._adhocForm = null;
    this._fuelForm = null;
    this._fuelEditForm = null;
    this._historyErrors = {};
    this._historyForm = {
      service_id: record.service_id,
      task_title: record.task_title || "",
      vehicle_name: record.vehicle_name,
      completed_mileage: record.completed_mileage != null ? Math.round(record.completed_mileage) : "",
      completed_date: record.completed_date || "",
      cost: record.cost != null ? record.cost.toFixed(2) : "",
      notes: record.notes || "",
    };
  }

  closeHistoryForm() {
    this._historyForm = null;
    this._historyErrors = {};
  }

  openAdhocForm() {
    const vehicleId = this._filter !== "all" ? this._filter : this._vehicles[0]?.vehicle_id || "";
    this._completionForm = null;
    this._historyForm = null;
    this._fuelForm = null;
    this._fuelEditForm = null;
    this._adhocErrors = {};
    this._adhocForm = {
      vehicle_id: vehicleId,
      title: "",
      completed_date: new Date().toISOString().slice(0, 10),
      completed_mileage: "",
      cost: "",
      category: "",
      notes: "",
    };
  }

  closeAdhocForm() {
    this._adhocForm = null;
    this._adhocErrors = {};
  }

  openFuelForm() {
    const vehicleId = this._filter !== "all" ? this._filter : this._vehicles[0]?.vehicle_id || "";
    this._completionForm = null;
    this._historyForm = null;
    this._adhocForm = null;
    this._fuelEditForm = null;
    this._fuelErrors = {};
    this._fuelForm = {
      vehicle_id: vehicleId,
      purchase_date: new Date().toISOString().slice(0, 10),
      gallons: "",
      total_cost: "",
      price_per_gallon: "",
      notes: "",
    };
  }

  closeFuelForm() {
    this._fuelForm = null;
    this._fuelErrors = {};
  }

  openFuelEditForm(purchaseId) {
    const record = this._gasPurchases.find((p) => p.purchase_id === purchaseId);
    if (!record) return;
    this._completionForm = null;
    this._historyForm = null;
    this._adhocForm = null;
    this._fuelForm = null;
    this._fuelEditErrors = {};
    this._fuelEditForm = {
      purchase_id: record.purchase_id,
      vehicle_name: record.vehicle_name,
      purchase_date: record.purchase_date || "",
      gallons: record.gallons != null ? record.gallons : "",
      total_cost: record.total_cost != null ? record.total_cost.toFixed(2) : "",
      price_per_gallon: record.price_per_gallon != null ? record.price_per_gallon.toFixed(3) : "",
      mileage: record.mileage != null ? Math.round(record.mileage) : "",
      notes: record.notes || "",
    };
  }

  closeFuelEditForm() {
    this._fuelEditForm = null;
    this._fuelEditErrors = {};
  }

  // ---------------------------------------------------------------------
  // Validation
  // ---------------------------------------------------------------------

  validateFuelForm() {
    const errors = {};
    const f = this._fuelForm;
    if (!f) return errors;
    if (!f.vehicle_id) errors.vehicle_id = "Vehicle is required.";
    if (!f.purchase_date) errors.purchase_date = "Date is required.";
    else if (!/^\d{4}-\d{2}-\d{2}$/.test(f.purchase_date)) errors.purchase_date = "Use YYYY-MM-DD.";
    if (f.total_cost === "") errors.total_cost = "Total cost is required.";
    else if (isNaN(Number(f.total_cost)) || Number(f.total_cost) < 0) errors.total_cost = "Enter a valid amount.";
    if (f.gallons !== "" && (isNaN(Number(f.gallons)) || Number(f.gallons) <= 0)) errors.gallons = "Enter a positive number.";
    if (f.price_per_gallon !== "" && (isNaN(Number(f.price_per_gallon)) || Number(f.price_per_gallon) <= 0)) errors.price_per_gallon = "Enter a positive number.";
    return errors;
  }

  validateFuelEditForm() {
    const errors = {};
    const f = this._fuelEditForm;
    if (!f) return errors;
    if (!f.purchase_date) errors.purchase_date = "Date is required.";
    else if (!/^\d{4}-\d{2}-\d{2}$/.test(f.purchase_date)) errors.purchase_date = "Use YYYY-MM-DD.";
    if (f.total_cost !== "" && (isNaN(Number(f.total_cost)) || Number(f.total_cost) < 0)) errors.total_cost = "Enter a valid amount.";
    if (f.gallons !== "" && (isNaN(Number(f.gallons)) || Number(f.gallons) <= 0)) errors.gallons = "Enter a positive number.";
    if (f.price_per_gallon !== "" && (isNaN(Number(f.price_per_gallon)) || Number(f.price_per_gallon) <= 0)) errors.price_per_gallon = "Enter a positive number.";
    if (f.mileage !== "" && (isNaN(Number(f.mileage)) || Number(f.mileage) < 0)) errors.mileage = "Enter 0 or greater.";
    return errors;
  }

  validateAdhocForm() {
    const errors = {};
    const f = this._adhocForm;
    if (!f) return errors;
    if (!f.vehicle_id) errors.vehicle_id = "Vehicle is required.";
    if (!f.title || !f.title.trim()) errors.title = "Title is required.";
    if (f.completed_date && !/^\d{4}-\d{2}-\d{2}$/.test(f.completed_date)) errors.completed_date = "Use YYYY-MM-DD.";
    if (f.completed_mileage !== "" && (isNaN(Number(f.completed_mileage)) || Number(f.completed_mileage) < 0)) errors.completed_mileage = "Enter 0 or greater.";
    if (f.cost !== "" && (isNaN(Number(f.cost)) || Number(f.cost) < 0)) errors.cost = "Enter a valid amount.";
    return errors;
  }

  validateHistoryForm() {
    const errors = {};
    const f = this._historyForm;
    if (!f) return errors;
    if (!f.task_title || !f.task_title.trim()) errors.task_title = "Title is required.";
    if (!f.completed_date) errors.completed_date = "Date is required.";
    else if (!/^\d{4}-\d{2}-\d{2}$/.test(f.completed_date)) errors.completed_date = "Use YYYY-MM-DD.";
    if (f.completed_mileage !== "" && (isNaN(Number(f.completed_mileage)) || Number(f.completed_mileage) < 0)) errors.completed_mileage = "Enter 0 or greater.";
    if (f.cost !== "" && (isNaN(Number(f.cost)) || Number(f.cost) < 0)) errors.cost = "Enter a valid amount.";
    return errors;
  }

  validateCompletionForm() {
    const errors = {};
    const f = this._completionForm;
    if (!f) return errors;
    if (f.completed_date && !/^\d{4}-\d{2}-\d{2}$/.test(f.completed_date)) errors.completed_date = "Use YYYY-MM-DD.";
    if (f.completed_mileage !== "" && (isNaN(Number(f.completed_mileage)) || Number(f.completed_mileage) < 0)) errors.completed_mileage = "Enter 0 or greater.";
    if (f.cost !== "" && (isNaN(Number(f.cost)) || Number(f.cost) < 0)) errors.cost = "Enter a valid amount.";
    return errors;
  }

  validateTaskEditForm() {
    const errors = {};
    const f = this._taskEditForm;
    if (!f) return errors;
    if (f.interval_miles !== "" && (isNaN(Number(f.interval_miles)) || Number(f.interval_miles) <= 0)) errors.interval_miles = "Enter a positive number.";
    if (f.next_due_mileage !== "" && (isNaN(Number(f.next_due_mileage)) || Number(f.next_due_mileage) < 0)) errors.next_due_mileage = "Enter 0 or greater.";
    if (f.next_due_mileage_override !== "" && (isNaN(Number(f.next_due_mileage_override)) || Number(f.next_due_mileage_override) < 0)) errors.next_due_mileage_override = "Enter 0 or greater.";
    return errors;
  }

  // ---------------------------------------------------------------------
  // Actions (WS calls)
  // ---------------------------------------------------------------------

  async addVehicle() {
    this._error = "";
    try {
      const vehicleId = this._vehicleForm.vehicle_id.trim();
      const name = this._vehicleForm.name.trim();
      if (!vehicleId) throw new Error("Vehicle ID is required.");
      if (!name) throw new Error("Display Name is required.");
      if (this._vehicleForm.odometer_source_type === "entity" && !this._vehicleForm.odometer_entity.trim()) {
        throw new Error("Odometer Entity is required when the source is Entity.");
      }
      if (this._vehicleForm.odometer_source_type === "manual" && this._vehicleForm.manual_odometer === "") {
        throw new Error("Manual Odometer is required when the source is Manual.");
      }
      await this.hass.callWS({
        type: "vehicle_maintenance/add_vehicle",
        vehicle_id: vehicleId,
        name,
        odometer_source_type: this._vehicleForm.odometer_source_type,
        odometer_entity: this._vehicleForm.odometer_source_type === "entity" ? this._vehicleForm.odometer_entity : undefined,
        manual_odometer: this._vehicleForm.odometer_source_type === "manual" && this._vehicleForm.manual_odometer !== "" ? Number(this._vehicleForm.manual_odometer) : undefined,
        due_soon_miles: Number(this._vehicleForm.due_soon_miles || 250),
      });
      this.resetVehicleForm();
      await this.loadData();
    } catch (err) {
      this._error = err?.message || String(err);
    }
  }

  async deleteVehicle(vehicleId) {
    if (!window.confirm("Delete this vehicle and all of its maintenance tasks?")) return;
    this._error = "";
    try {
      await this.hass.callWS({ type: "vehicle_maintenance/delete_vehicle", vehicle_id: vehicleId });
      if (this._filter === vehicleId) this._filter = "all";
      if (this._taskForm.vehicle_id === vehicleId) this._taskForm = { ...this._taskForm, vehicle_id: "" };
      await this.loadData();
    } catch (err) {
      this._error = err?.message || String(err);
    }
  }

  async addTask() {
    this._error = "";
    try {
      const title = this._taskForm.title.trim();
      if (!this._taskForm.vehicle_id) throw new Error("Vehicle is required.");
      if (!title) throw new Error("Title is required.");
      if (!this._taskForm.interval_miles && !this._taskForm.interval_months && !this._taskForm.interval_days) {
        throw new Error("Enter at least one interval: Miles, Months, or Days.");
      }
      await this.hass.callWS({
        type: "vehicle_maintenance/add_task",
        vehicle_id: this._taskForm.vehicle_id,
        title,
        category: this._taskForm.category || undefined,
        icon: this._taskForm.icon.trim() || undefined,
        interval_miles: this._taskForm.interval_miles ? Number(this._taskForm.interval_miles) : undefined,
        interval_months: this._taskForm.interval_months ? Number(this._taskForm.interval_months) : undefined,
        interval_days: this._taskForm.interval_days ? Number(this._taskForm.interval_days) : undefined,
        due_soon_miles: this._taskForm.due_soon_miles ? Number(this._taskForm.due_soon_miles) : undefined,
        last_service_mileage: this._taskForm.last_service_mileage ? Number(this._taskForm.last_service_mileage) : undefined,
        last_service_date: this._taskForm.last_service_date || undefined,
        notes: this._taskForm.notes || "",
      });
      this.resetTaskForm();
      await this.loadData();
    } catch (err) {
      this._error = err?.message || String(err);
    }
  }

  async deleteTask(taskId) {
    if (!window.confirm("Delete this maintenance task?")) return;
    this._error = "";
    try {
      await this.hass.callWS({ type: "vehicle_maintenance/delete_task", task_id: taskId });
      await this.loadData();
    } catch (err) {
      this._error = err?.message || String(err);
    }
  }

  async saveTaskEdit() {
    if (!this._taskEditForm) return;
    this._taskEditErrors = this.validateTaskEditForm();
    if (Object.values(this._taskEditErrors).some(Boolean)) return;
    this._error = "";
    try {
      await this.hass.callWS({
        type: "vehicle_maintenance/update_task",
        task_id: this._taskEditForm.task_id,
        clear_next_due_mileage_override: this._taskEditForm.next_due_mileage_override === "",
        ...(this._taskEditForm.next_due_mileage_override !== "" ? { next_due_mileage_override: Number(this._taskEditForm.next_due_mileage_override) } : {}),
      });
      this._taskEditForm = null;
      this._taskEditErrors = {};
      await this.loadData();
    } catch (err) {
      this._error = err?.message || String(err);
    }
  }

  async clearTaskOverride() {
    if (!this._taskEditForm) return;
    this._error = "";
    try {
      await this.hass.callWS({ type: "vehicle_maintenance/update_task", task_id: this._taskEditForm.task_id, clear_next_due_mileage_override: true });
      this._taskEditForm = null;
      this._taskEditErrors = {};
      await this.loadData();
    } catch (err) {
      this._error = err?.message || String(err);
    }
  }

  async saveCompletion() {
    if (!this._completionForm) return;
    this._completionErrors = this.validateCompletionForm();
    if (Object.values(this._completionErrors).some(Boolean)) return;
    this._error = "";
    try {
      await this.hass.callWS({
        type: "vehicle_maintenance/complete_task",
        task_id: this._completionForm.task_id,
        completed_mileage: this._completionForm.completed_mileage ? Number(this._completionForm.completed_mileage) : undefined,
        completed_date: this._completionForm.completed_date || undefined,
        cost: this._completionForm.cost ? Number(this._completionForm.cost) : undefined,
        notes: this._completionForm.notes || "",
      });
      this._completionForm = null;
      this._completionErrors = {};
      await this.loadData();
    } catch (err) {
      this._error = err?.message || String(err);
    }
  }

  async saveHistory() {
    if (!this._historyForm) return;
    this._historyErrors = this.validateHistoryForm();
    if (Object.values(this._historyErrors).some(Boolean)) return;
    this._error = "";
    try {
      await this.hass.callWS({
        type: "vehicle_maintenance/update_service_history",
        service_id: this._historyForm.service_id,
        task_title: this._historyForm.task_title,
        completed_mileage: this._historyForm.completed_mileage ? Number(this._historyForm.completed_mileage) : undefined,
        completed_date: this._historyForm.completed_date || undefined,
        cost: this._historyForm.cost ? Number(this._historyForm.cost) : undefined,
        notes: this._historyForm.notes || "",
      });
      this._historyForm = null;
      this._historyErrors = {};
      await this.loadData();
    } catch (err) {
      this._error = err?.message || String(err);
    }
  }

  async saveAdhoc() {
    if (!this._adhocForm) return;
    this._adhocErrors = this.validateAdhocForm();
    if (Object.values(this._adhocErrors).some(Boolean)) return;
    this._error = "";
    try {
      await this.hass.callWS({
        type: "vehicle_maintenance/add_adhoc_service_event",
        vehicle_id: this._adhocForm.vehicle_id,
        title: this._adhocForm.title.trim(),
        completed_mileage: this._adhocForm.completed_mileage ? Number(this._adhocForm.completed_mileage) : undefined,
        completed_date: this._adhocForm.completed_date || undefined,
        cost: this._adhocForm.cost ? Number(this._adhocForm.cost) : undefined,
        notes: this._adhocForm.notes || "",
        category: this._adhocForm.category || undefined,
      });
      this._adhocForm = null;
      this._adhocErrors = {};
      await this.loadData();
    } catch (err) {
      this._error = err?.message || String(err);
    }
  }

  async saveFuel() {
    if (!this._fuelForm) return;
    this._fuelErrors = this.validateFuelForm();
    if (Object.values(this._fuelErrors).some(Boolean)) return;
    this._error = "";
    try {
      await this.hass.callWS({
        type: "vehicle_maintenance/add_gas_purchase",
        vehicle_id: this._fuelForm.vehicle_id,
        purchase_date: this._fuelForm.purchase_date,
        total_cost: this._fuelForm.total_cost ? Number(this._fuelForm.total_cost) : undefined,
        gallons: this._fuelForm.gallons ? Number(this._fuelForm.gallons) : undefined,
        price_per_gallon: this._fuelForm.price_per_gallon ? Number(this._fuelForm.price_per_gallon) : undefined,
        notes: this._fuelForm.notes || "",
      });
      this._fuelForm = null;
      this._fuelErrors = {};
      await this.loadData();
    } catch (err) {
      this._error = err?.message || String(err);
    }
  }

  async saveFuelEdit() {
    if (!this._fuelEditForm) return;
    this._fuelEditErrors = this.validateFuelEditForm();
    if (Object.values(this._fuelEditErrors).some(Boolean)) return;
    this._error = "";
    try {
      await this.hass.callWS({
        type: "vehicle_maintenance/update_gas_purchase",
        purchase_id: this._fuelEditForm.purchase_id,
        purchase_date: this._fuelEditForm.purchase_date || undefined,
        total_cost: this._fuelEditForm.total_cost ? Number(this._fuelEditForm.total_cost) : undefined,
        gallons: this._fuelEditForm.gallons ? Number(this._fuelEditForm.gallons) : undefined,
        price_per_gallon: this._fuelEditForm.price_per_gallon ? Number(this._fuelEditForm.price_per_gallon) : undefined,
        mileage: this._fuelEditForm.mileage ? Number(this._fuelEditForm.mileage) : undefined,
        notes: this._fuelEditForm.notes || "",
      });
      this._fuelEditForm = null;
      this._fuelEditErrors = {};
      await this.loadData();
    } catch (err) {
      this._error = err?.message || String(err);
    }
  }

  async deleteFuel(purchaseId) {
    if (!window.confirm("Delete this fuel purchase record?")) return;
    this._error = "";
    try {
      await this.hass.callWS({ type: "vehicle_maintenance/delete_gas_purchase", purchase_id: purchaseId });
      await this.loadData();
    } catch (err) {
      this._error = err?.message || String(err);
    }
  }

  // ---------------------------------------------------------------------
  // Render helpers
  // ---------------------------------------------------------------------

  renderFieldError(error) {
    return error ? html`<div class="field-error">${error}</div>` : "";
  }

  renderBackdrop(closeFn, content) {
    return html`
      <div
        class="dialog-backdrop"
        @click=${(e) => {
          if (e.target === e.currentTarget) closeFn();
        }}
      >
        <div class="dialog-card" @click=${(e) => e.stopPropagation()}>${content}</div>
      </div>
    `;
  }

  renderCompletionEditor() {
    if (!this._completionForm) return "";
    const f = this._completionForm;
    return this.renderBackdrop(
      () => this.closeCompletionForm(),
      html`
        <div class="editor-header">
          <div>
            <h3>Complete Maintenance</h3>
            <div class="summary">${f.vehicle_name} · ${f.task_title}</div>
          </div>
          <button class="mini secondary" @click=${() => this.closeCompletionForm()}>Close</button>
        </div>
        <div class="field-grid two">
          <label
            >Completed Mileage
            <input type="number" min="0" step="1" .value=${f.completed_mileage} @input=${(e) => this._onCompletionField("completed_mileage", e)} />
            ${this.renderFieldError(this._completionErrors.completed_mileage)}
          </label>
          <label
            >Completed Date
            <input type="date" .value=${f.completed_date} @input=${(e) => this._onCompletionField("completed_date", e)} />
            ${this.renderFieldError(this._completionErrors.completed_date)}
          </label>
          <label
            >Service Cost
            <input type="number" min="0" step="0.01" .value=${f.cost} @input=${(e) => this._onCompletionField("cost", e)} />
            ${this.renderFieldError(this._completionErrors.cost)}
          </label>
        </div>
        <div style="margin-top:12px">
          <label>Service Notes<textarea .value=${f.notes} @input=${(e) => this._onCompletionField("notes", e)}></textarea></label>
        </div>
        <div class="actions">
          <button class="primary" @click=${() => this.saveCompletion()}>Save Completion</button>
          <button class="secondary" @click=${() => this.closeCompletionForm()}>Cancel</button>
        </div>
      `
    );
  }

  renderHistoryEditor() {
    if (!this._historyForm) return "";
    const f = this._historyForm;
    return this.renderBackdrop(
      () => this.closeHistoryForm(),
      html`
        <div class="editor-header">
          <div>
            <h3>Edit Service History</h3>
            <div class="summary">${f.vehicle_name}</div>
          </div>
          <button class="mini secondary" @click=${() => this.closeHistoryForm()}>Close</button>
        </div>
        <div class="field-grid two">
          <label
            >Service Title
            <input .value=${f.task_title} @input=${(e) => this._onHistoryField("task_title", e)} />
            ${this.renderFieldError(this._historyErrors.task_title)}
          </label>
          <label
            >Completed Mileage
            <input type="number" min="0" step="1" .value=${f.completed_mileage} @input=${(e) => this._onHistoryField("completed_mileage", e)} />
            ${this.renderFieldError(this._historyErrors.completed_mileage)}
          </label>
          <label
            >Completed Date
            <input type="date" .value=${f.completed_date} @input=${(e) => this._onHistoryField("completed_date", e)} />
            ${this.renderFieldError(this._historyErrors.completed_date)}
          </label>
          <label
            >Service Cost
            <input type="number" min="0" step="0.01" .value=${f.cost} @input=${(e) => this._onHistoryField("cost", e)} />
            ${this.renderFieldError(this._historyErrors.cost)}
          </label>
        </div>
        <div style="margin-top:12px">
          <label>Service Notes<textarea .value=${f.notes} @input=${(e) => this._onHistoryField("notes", e)}></textarea></label>
        </div>
        <div class="actions">
          <button class="primary" @click=${() => this.saveHistory()}>Save History</button>
          <button class="secondary" @click=${() => this.closeHistoryForm()}>Cancel</button>
        </div>
      `
    );
  }

  renderAdhocEditor() {
    if (!this._adhocForm) return "";
    const f = this._adhocForm;
    return this.renderBackdrop(
      () => this.closeAdhocForm(),
      html`
        <div class="editor-header">
          <div>
            <h3>Log Service Event</h3>
            <div class="summary">Record a one-off service not tied to a scheduled task</div>
          </div>
          <button class="mini secondary" @click=${() => this.closeAdhocForm()}>Close</button>
        </div>
        <div class="field-grid two">
          <label
            >Vehicle
            <select .value=${f.vehicle_id} @change=${(e) => this._onAdhocField("vehicle_id", e)}>
              ${this._vehicles.map((v) => html`<option value=${v.vehicle_id}>${v.name}</option>`)}
            </select>
            ${this.renderFieldError(this._adhocErrors.vehicle_id)}
          </label>
          <label
            >Service Title
            <input .value=${f.title} @input=${(e) => this._onAdhocField("title", e)} />
            ${this.renderFieldError(this._adhocErrors.title)}
          </label>
          <label
            >Completed Date
            <input type="date" .value=${f.completed_date} @input=${(e) => this._onAdhocField("completed_date", e)} />
            ${this.renderFieldError(this._adhocErrors.completed_date)}
          </label>
          <label
            >Mileage (optional)
            <input type="number" min="0" step="1" .value=${f.completed_mileage} @input=${(e) => this._onAdhocField("completed_mileage", e)} />
            ${this.renderFieldError(this._adhocErrors.completed_mileage)}
          </label>
          <label
            >Cost (optional)
            <input type="number" min="0" step="0.01" .value=${f.cost} @input=${(e) => this._onAdhocField("cost", e)} />
            ${this.renderFieldError(this._adhocErrors.cost)}
          </label>
          <label
            >Category (optional)
            <select .value=${f.category} @change=${(e) => this._onAdhocField("category", e)}>
              ${ADHOC_CATEGORY_OPTIONS.map((c) => html`<option value=${c}>${c === "" ? "— none —" : c.charAt(0).toUpperCase() + c.slice(1)}</option>`)}
            </select>
          </label>
        </div>
        <div style="margin-top:12px">
          <label>Notes (optional)<textarea .value=${f.notes} @input=${(e) => this._onAdhocField("notes", e)}></textarea></label>
        </div>
        <div class="actions">
          <button class="primary" @click=${() => this.saveAdhoc()}>Save Event</button>
          <button class="secondary" @click=${() => this.closeAdhocForm()}>Cancel</button>
        </div>
      `
    );
  }

  renderFuelEditor() {
    if (!this._fuelForm) return "";
    const f = this._fuelForm;
    return this.renderBackdrop(
      () => this.closeFuelForm(),
      html`
        <div class="editor-header">
          <div>
            <h3>Log Fill-Up</h3>
            <div class="summary">Record a fuel purchase</div>
          </div>
          <button class="mini secondary" @click=${() => this.closeFuelForm()}>Close</button>
        </div>
        <div class="field-grid two">
          <label
            >Vehicle
            <select .value=${f.vehicle_id} @change=${(e) => this._onFuelField("vehicle_id", e)}>
              ${this._vehicles.map((v) => html`<option value=${v.vehicle_id}>${v.name}</option>`)}
            </select>
            ${this.renderFieldError(this._fuelErrors.vehicle_id)}
          </label>
          <label
            >Date
            <input type="date" .value=${f.purchase_date} @input=${(e) => this._onFuelField("purchase_date", e)} />
            ${this.renderFieldError(this._fuelErrors.purchase_date)}
          </label>
          <label
            >Total Cost ($)
            <input type="number" min="0" step="0.01" placeholder="e.g. 52.40" .value=${f.total_cost} @input=${(e) => this._onFuelField("total_cost", e)} />
            ${this.renderFieldError(this._fuelErrors.total_cost)}
          </label>
          <label
            >Gallons (optional)
            <input type="number" min="0" step="0.001" placeholder="e.g. 14.250" .value=${f.gallons} @input=${(e) => this._onFuelField("gallons", e)} />
            ${this.renderFieldError(this._fuelErrors.gallons)}
          </label>
          <label
            >Price/Gal (optional)
            <input type="number" min="0" step="0.001" placeholder="e.g. 3.679" .value=${f.price_per_gallon} @input=${(e) => this._onFuelField("price_per_gallon", e)} />
            ${this.renderFieldError(this._fuelErrors.price_per_gallon)}
          </label>
        </div>
        <div style="margin-top:12px">
          <label>Notes (optional)<textarea .value=${f.notes} @input=${(e) => this._onFuelField("notes", e)}></textarea></label>
        </div>
        <div class="actions">
          <button class="primary" @click=${() => this.saveFuel()}>Save Fill-Up</button>
          <button class="secondary" @click=${() => this.closeFuelForm()}>Cancel</button>
        </div>
      `
    );
  }

  renderFuelEditDialog() {
    if (!this._fuelEditForm) return "";
    const f = this._fuelEditForm;
    return this.renderBackdrop(
      () => this.closeFuelEditForm(),
      html`
        <div class="editor-header">
          <div>
            <h3>Edit Fill-Up</h3>
            <div class="summary">${f.vehicle_name}</div>
          </div>
          <button class="mini secondary" @click=${() => this.closeFuelEditForm()}>Close</button>
        </div>
        <div class="field-grid two">
          <label
            >Date
            <input type="date" .value=${f.purchase_date} @input=${(e) => this._onFuelEditField("purchase_date", e)} />
            ${this.renderFieldError(this._fuelEditErrors.purchase_date)}
          </label>
          <label
            >Total Cost ($)
            <input type="number" min="0" step="0.01" .value=${f.total_cost} @input=${(e) => this._onFuelEditField("total_cost", e)} />
            ${this.renderFieldError(this._fuelEditErrors.total_cost)}
          </label>
          <label
            >Gallons
            <input type="number" min="0" step="0.001" .value=${f.gallons} @input=${(e) => this._onFuelEditField("gallons", e)} />
            ${this.renderFieldError(this._fuelEditErrors.gallons)}
          </label>
          <label
            >Price/Gal
            <input type="number" min="0" step="0.001" .value=${f.price_per_gallon} @input=${(e) => this._onFuelEditField("price_per_gallon", e)} />
            ${this.renderFieldError(this._fuelEditErrors.price_per_gallon)}
          </label>
          <label
            >Odometer
            <input type="number" min="0" step="1" .value=${f.mileage} @input=${(e) => this._onFuelEditField("mileage", e)} />
            ${this.renderFieldError(this._fuelEditErrors.mileage)}
          </label>
        </div>
        <div style="margin-top:12px">
          <label>Notes<textarea .value=${f.notes} @input=${(e) => this._onFuelEditField("notes", e)}></textarea></label>
        </div>
        <div class="actions">
          <button class="primary" @click=${() => this.saveFuelEdit()}>Save Changes</button>
          <button class="secondary" @click=${() => this.closeFuelEditForm()}>Cancel</button>
        </div>
      `
    );
  }

  renderTaskEditor() {
    if (!this._taskEditForm) return "";
    const f = this._taskEditForm;
    const calculatedNextDue = f.next_due_mileage !== "" ? `${Math.round(f.next_due_mileage)} mi` : "n/a";
    const intervalMiles = f.interval_miles !== "" ? `${Math.round(f.interval_miles)} mi` : "n/a";
    return this.renderBackdrop(
      () => this.closeTaskEditForm(),
      html`
        <div class="editor-header">
          <div>
            <h3>Edit Due Mileage</h3>
            <div class="summary">${f.vehicle_name} · ${f.task_title}</div>
          </div>
          <button class="mini secondary" @click=${() => this.closeTaskEditForm()}>Close</button>
        </div>
        <div class="helper">Interval: ${intervalMiles}. Calculated next due mileage: ${calculatedNextDue}. Leave override blank to use the calculated schedule.</div>
        <div class="field-grid two" style="margin-top:12px;">
          <label
            >Next Due Mileage Override
            <input type="number" min="0" step="1" .value=${f.next_due_mileage_override} @input=${(e) => this._onTaskEditField("next_due_mileage_override", e)} />
            ${this.renderFieldError(this._taskEditErrors.next_due_mileage_override)}
          </label>
        </div>
        <div class="actions">
          <button class="primary" @click=${() => this.saveTaskEdit()}>Save Override</button>
          <button class="secondary" @click=${() => this.clearTaskOverride()}>Clear Override</button>
          <button class="secondary" @click=${() => this.closeTaskEditForm()}>Cancel</button>
        </div>
      `
    );
  }

  renderTasksTable() {
    const tasks = this.filteredTasks();
    if (!tasks.length) return html`<div class="empty">No maintenance tasks found for the current filter.</div>`;

    return html`
      <div class="table-scroll">
        <table class="tasks-table">
          <thead>
            <tr>
              <th>Task</th>
              <th>Vehicle</th>
              <th>Category</th>
              <th>Rule</th>
              <th>Due Soon</th>
              <th>Status</th>
              <th>Next Due</th>
              <th>Last Service</th>
              <th></th>
            </tr>
          </thead>
          <tbody>
            ${tasks.map((task) => {
              const nextDueMileage = task.next_due_mileage ? `${Math.round(task.next_due_mileage)} mi` : "";
              const nextDueDate = task.next_due_date || "";
              const lastServiceMileage = task.last_service_mileage ? `${Math.round(task.last_service_mileage)} mi` : "";
              const lastServiceDate = task.last_service_date || "";
              const categoryLabel = task.category_label || "General";
              const dueSoonMiles = task.due_soon_miles != null ? `${Math.round(task.due_soon_miles)} mi` : "Vehicle default";
              const intervalDetail = [task.interval_miles ? `${task.interval_miles} mi` : null, task.interval_months ? `${task.interval_months} mo` : null, task.interval_days ? `${task.interval_days} d` : null]
                .filter(Boolean)
                .join(" / ");
              const statusClass = `status-${task.status.toLowerCase().replace(/\s+/g, "-")}`;
              return html`
                <tr>
                  <td>
                    <div>${task.title}</div>
                    ${task.notes ? html`<div class="subline">${task.notes}</div>` : ""}
                  </td>
                  <td>${task.vehicle_name}</td>
                  <td><span class="category-pill">${categoryLabel}</span></td>
                  <td>
                    <div>${task.rule}</div>
                    ${intervalDetail ? html`<div class="subline">${intervalDetail}</div>` : ""}
                    ${task.status_detail ? html`<div class="subline">${task.status_detail}</div>` : ""}
                  </td>
                  <td>${dueSoonMiles}</td>
                  <td><span class="status ${statusClass}">${task.status}</span></td>
                  <td>
                    ${nextDueMileage ? html`<div>${nextDueMileage}</div>` : ""}
                    ${nextDueDate ? html`<div class="subline">${nextDueDate}</div>` : ""}
                    ${!nextDueMileage && !nextDueDate ? html`<div>n/a</div>` : ""}
                  </td>
                  <td>
                    ${lastServiceMileage ? html`<div>${lastServiceMileage}</div>` : ""}
                    ${lastServiceDate ? html`<div class="subline">${lastServiceDate}</div>` : ""}
                    ${!lastServiceMileage && !lastServiceDate ? html`<div>n/a</div>` : ""}
                  </td>
                  <td class="actions-cell">
                    <button class="mini secondary" @click=${() => this.openTaskEditForm(task.task_id)}>Edit Due</button>
                    <button class="mini primary" @click=${() => this.openCompletionForm(task.task_id)}>Complete</button>
                    <button class="mini danger" @click=${() => this.deleteTask(task.task_id)}>Delete</button>
                  </td>
                </tr>
              `;
            })}
          </tbody>
        </table>
      </div>
    `;
  }

  renderServiceHistoryTable() {
    const serviceRecords = this.filteredServiceHistory().map((r) => ({ _type: "service", _date: r.completed_date || "", _data: r }));
    const fuelRecords = this.filteredGasPurchases().map((p) => ({ _type: "fuel", _date: p.purchase_date || "", _data: p }));
    const combined = [...serviceRecords, ...fuelRecords].sort((a, b) => b._date.localeCompare(a._date));

    if (!combined.length) return html`<div class="empty">No service or fuel history yet.</div>`;

    const showVehicle = this._filter === "all";

    return html`
      <div class="table-scroll">
        <table class="tasks-table">
          <thead>
            <tr>
              <th>Event</th>
              ${showVehicle ? html`<th>Vehicle</th>` : ""}
              <th>Mileage</th>
              <th>Date</th>
              <th>Cost</th>
              <th>Notes</th>
              <th></th>
            </tr>
          </thead>
          <tbody>
            ${combined.slice(0, 50).map((item) => {
              if (item._type === "fuel") {
                const p = item._data;
                const ppg = p.price_per_gallon != null ? `$${p.price_per_gallon.toFixed(3)}/gal` : p.gallons && p.total_cost ? `$${(p.total_cost / p.gallons).toFixed(3)}/gal` : "";
                const detail = [p.gallons != null ? `${p.gallons.toFixed(3)} gal` : null, ppg || null].filter(Boolean).join(" · ");
                return html`
                  <tr>
                    <td>
                      Fuel Fill-Up
                      <span class="tag-fuel">fuel</span>
                      ${detail ? html`<div class="subline">${detail}</div>` : ""}
                    </td>
                    ${showVehicle ? html`<td>${p.vehicle_name}</td>` : ""}
                    <td>${p.mileage != null ? `${Math.round(p.mileage).toLocaleString()} mi` : "n/a"}</td>
                    <td>${p.purchase_date}</td>
                    <td>${p.total_cost != null ? `$${p.total_cost.toFixed(2)}` : "n/a"}</td>
                    <td>${p.notes && p.notes !== "imported from sheet" ? p.notes : ""}</td>
                    <td class="actions-cell">
                      <button class="mini secondary" @click=${() => this.openFuelEditForm(p.purchase_id)}>Edit</button>
                      <button class="mini danger" @click=${() => this.deleteFuel(p.purchase_id)}>Delete</button>
                    </td>
                  </tr>
                `;
              }
              const record = item._data;
              return html`
                <tr>
                  <td>
                    ${record.task_title}
                    ${record.task_id == null ? html`<span class="tag-manual">manual</span>` : ""}
                  </td>
                  ${showVehicle ? html`<td>${record.vehicle_name}</td>` : ""}
                  <td>${record.completed_mileage != null ? `${Math.round(record.completed_mileage)} mi` : "n/a"}</td>
                  <td>${record.completed_date}</td>
                  <td>${record.cost != null ? `$${record.cost.toFixed(2)}` : "n/a"}</td>
                  <td>${record.notes || ""}</td>
                  <td class="actions-cell">
                    <button class="mini secondary" @click=${() => this.openHistoryForm(record.service_id)}>Edit</button>
                  </td>
                </tr>
              `;
            })}
          </tbody>
        </table>
      </div>
    `;
  }

  render() {
    const tasks = this.filteredTasks();
    const dueCount = tasks.filter((task) => task.is_due).length;
    const soonCount = tasks.filter((task) => task.is_due_soon && !task.is_due).length;
    const fuelPurchases = this.filteredGasPurchases();
    const vf = this._vehicleForm;
    const tf = this._taskForm;

    return html`
      <div class="page">
        ${this.renderTopbar("Vehicle Maintenance")}
        <div class="layout">
          <div class="panel">
            <p class="intro">Manage vehicles and maintenance tasks here. Quick completion stays on the tablet dashboard; this panel is for setup and administration.</p>
            <h2>Tracked Vehicles</h2>
            <ul class="vehicle-list">
              ${this._vehicles.length
                ? this._vehicles.map(
                    (vehicle) => html`
                      <li>
                        <div class="vehicle-main">
                          <strong>${vehicle.name}</strong>
                          <span>${vehicle.vehicle_id}</span>
                          ${vehicle.odometer_error ? html`<span class="subline" style="color:#c62828;">${vehicle.odometer_error}</span>` : ""}
                        </div>
                        <button class="mini danger" @click=${() => this.deleteVehicle(vehicle.vehicle_id)}>Delete</button>
                      </li>
                    `
                  )
                : html`<li class="empty-row">No vehicles tracked yet.</li>`}
            </ul>

            <h2>Vehicle Setup</h2>
            <div class="helper">Vehicle ID is the stable internal key, like <code>farm_truck</code>. Display Name is the human-friendly label shown in the UI.</div>
            <div class="field-grid">
              <label>Vehicle ID<input .value=${vf.vehicle_id} @input=${(e) => this._onVehicleField("vehicle_id", e)} /></label>
              <label>Display Name<input .value=${vf.name} @input=${(e) => this._onVehicleField("name", e)} /></label>
              <label
                >Odometer Source
                <select .value=${vf.odometer_source_type} @change=${(e) => this._onVehicleField("odometer_source_type", e)}>
                  <option value="entity">Entity</option>
                  <option value="manual">Manual</option>
                </select>
              </label>
              <label>Due Soon Window<input type="number" min="0" step="10" .value=${vf.due_soon_miles} @input=${(e) => this._onVehicleField("due_soon_miles", e)} /></label>
              ${vf.odometer_source_type === "entity" ? html`<label>Odometer Entity<input .value=${vf.odometer_entity} @input=${(e) => this._onVehicleField("odometer_entity", e)} /></label>` : ""}
              ${vf.odometer_source_type === "manual" ? html`<label>Manual Odometer<input type="number" min="0" step="1" .value=${vf.manual_odometer} @input=${(e) => this._onVehicleField("manual_odometer", e)} /></label>` : ""}
            </div>
            <div class="actions">
              <button class="primary" @click=${() => this.addVehicle()}>Add Vehicle</button>
              <button class="secondary" @click=${() => this.resetVehicleForm()}>Clear</button>
            </div>

            <h2>Add Maintenance</h2>
            <div class="helper">Leave mileage, months, or last-service mileage blank to let the integration fill defaults where it can. Category gives the task structure for filtering and future reporting; icon is optional and should use an <code>mdi:</code> value.</div>
            <div class="field-grid two">
              <label
                >Vehicle
                <select .value=${tf.vehicle_id} @change=${(e) => this._onTaskField("vehicle_id", e)}>
                  ${this._vehicles.map((vehicle) => html`<option value=${vehicle.vehicle_id}>${vehicle.name}</option>`)}
                </select>
              </label>
              <label>Title<input .value=${tf.title} @input=${(e) => this._onTaskField("title", e)} /></label>
              <label
                >Category
                <select .value=${tf.category} @change=${(e) => this._onTaskField("category", e)}>
                  ${CATEGORY_OPTIONS.map(([value, label]) => html`<option value=${value}>${label}</option>`)}
                </select>
              </label>
              <label>Icon<input placeholder="mdi:wrench" .value=${tf.icon} @input=${(e) => this._onTaskField("icon", e)} /></label>
              <label>Interval Miles<input type="number" min="0" step="500" .value=${tf.interval_miles} @input=${(e) => this._onTaskField("interval_miles", e)} /></label>
              <label>Interval Months<input type="number" min="0" step="1" .value=${tf.interval_months} @input=${(e) => this._onTaskField("interval_months", e)} /></label>
              <label>Interval Days<input type="number" min="0" step="1" .value=${tf.interval_days} @input=${(e) => this._onTaskField("interval_days", e)} /></label>
              <label>Due Soon Miles<input type="number" min="0" step="10" .value=${tf.due_soon_miles} @input=${(e) => this._onTaskField("due_soon_miles", e)} /></label>
              <label>Last Service Mileage<input type="number" min="0" step="1" .value=${tf.last_service_mileage} @input=${(e) => this._onTaskField("last_service_mileage", e)} /></label>
              <label>Last Service Date<input type="date" .value=${tf.last_service_date} @input=${(e) => this._onTaskField("last_service_date", e)} /></label>
            </div>
            <div style="margin-top:12px">
              <label>Notes<textarea .value=${tf.notes} @input=${(e) => this._onTaskField("notes", e)}></textarea></label>
            </div>
            <div class="actions">
              <button class="accent" @click=${() => this.addTask()}>Add Maintenance</button>
              <button class="secondary" @click=${() => this.resetTaskForm()}>Clear</button>
            </div>
          </div>

          <div class="panel">
            <div class="table-toolbar">
              <div>
                <h2 style="margin:0 0 6px;">Maintenance Tasks</h2>
                <div class="summary">${this._filter === "all" ? "All vehicles" : this._filter} · ${tasks.length} tracked · ${dueCount} due · ${soonCount} due soon</div>
              </div>
              <label
                >Filter
                <select .value=${this._filter} @change=${(e) => (this._filter = e.target.value)}>
                  <option value="all">All</option>
                  ${this._vehicles.map((vehicle) => html`<option value=${vehicle.vehicle_id}>${vehicle.name}</option>`)}
                </select>
              </label>
            </div>
            ${this._error ? html`<div class="error">${this._error}</div>` : this._loading && !this._loaded ? html`<div class="empty">Loading vehicle maintenance data…</div>` : this.renderTasksTable()}
            <div style="height:20px"></div>
            <div class="table-toolbar" style="margin-bottom:12px;">
              <div>
                <h2 style="margin:0 0 6px;">Service &amp; Fuel History</h2>
                <div class="summary">${fuelPurchases.length} fuel · ${this.filteredServiceHistory().length} service · ${this._filter === "all" ? "all vehicles" : this._filter}</div>
              </div>
              <div style="display:flex;gap:8px;">
                <button class="secondary" @click=${() => this.openFuelForm()}>Log Fill-Up</button>
                <button class="secondary" @click=${() => this.openAdhocForm()}>Log Service</button>
              </div>
            </div>
            ${this._error ? "" : this.renderServiceHistoryTable()}
          </div>
        </div>
        ${this.renderTaskEditor()}
        ${this.renderCompletionEditor()}
        ${this.renderHistoryEditor()}
        ${this.renderAdhocEditor()}
        ${this.renderFuelEditor()}
        ${this.renderFuelEditDialog()}
      </div>
    `;
  }
}

customElements.define("vehicle-maintenance-panel", VehicleMaintenancePanel);
