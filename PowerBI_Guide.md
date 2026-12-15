# Power BI Desktop Step-by-Step Build Guide (Windows)
**Project #26: Supplier Delivery Performance Dashboard**

> **Note:** Power BI Desktop `.pbix` files must be authored inside Windows Power BI Desktop. Follow these exact click-by-click steps to build **`Supplier_Delivery_Dashboard.pbix`** from the cleaned CSVs in `output/`.

---

## Step 1: Load the 4 CSV Files (`Home -> Get data -> Text/CSV`)

Open **Power BI Desktop** -> click **Blank report**.

Load these exact **4 files** from your project's `output\` folder one by one via **Home -> Get data -> Text/CSV -> Load**:
1. `output\suppliers_clean.csv` (table name: `suppliers_clean`)
2. `output\items_clean.csv` (table name: `items_clean`)
3. `output\purchase_orders_fact.csv` (table name: `purchase_orders_fact`)
4. `output\quarantine_deliveries.csv` (table name: `quarantine_deliveries`)

### Verify Date and Numeric Types
Click **Home -> Transform data** (Power Query Editor) and verify column data types on the left of each header:
- In `purchase_orders_fact`:
  - `order_date`, `promised_date`, `actual_delivery_date` -> **Date** (calendar icon). If any date imports as **ABC (Text)**, click `ABC` -> select **Date** -> **Replace current**.
  - `po_id`, `supplier_id`, `item_id`, `ordered_qty`, `received_qty`, `delay_days`, `is_early`, `is_on_time`, `is_in_full`, `is_otif` -> **Whole Number (`123`)**.
  - `unit_cost`, `po_value`, `received_value` -> **Decimal Number (`1.2`)**.
- In `suppliers_clean`: `supplier_id`, `sla_lead_days` -> **Whole Number**.
- In `items_clean`: `item_id` -> **Whole Number**; `unit_cost` -> **Decimal Number**.
- In `quarantine_deliveries`: `audit_id` -> **Whole Number**; keep date columns as **Text** (since `actual_delivery_date` contains blanks).

Click **Home -> Close & Apply**.

---

## Step 2: Configure Star-Schema Relationships (`Model view`)

Click the **Model view** icon (bottom icon on the far-left vertical rail — three connected boxes).

### Relationships to KEEP (Exact `1 -> *` Links)
Verify these **2 active relationships** exist:
1. `suppliers_clean[supplier_id]` (**1**) -> `purchase_orders_fact[supplier_id]` (**\***), Cross-filter direction: **Single**
2. `items_clean[item_id]` (**1**) -> `purchase_orders_fact[item_id]` (**\***), Cross-filter direction: **Single**

**If either link is missing (drag-and-drop manually):**
1. Click and hold `supplier_id` inside `suppliers_clean`, drag it onto `supplier_id` inside `purchase_orders_fact`, and release.
2. In the relationship dialog, confirm **Cardinality = One to many (1:\*)**, **Cross-filter direction = Single**, and **Make this relationship active** is checked -> click **Save / OK**.
3. Repeat for `items_clean[item_id]` -> `purchase_orders_fact[item_id]`.

### CRITICAL WARNING: Isolate the Quarantine Table
Power BI may auto-detect relationships between `quarantine_deliveries` and `suppliers_clean`, `items_clean`, or `purchase_orders_fact`.
- **DELETE EVERY relationship line connected to `quarantine_deliveries`!**
- Right-click any line touching `quarantine_deliveries` -> **Delete** -> **Yes**.
- `quarantine_deliveries` must stand completely alone so invalid records never distort valid OTIF KPIs.

---

## Step 3: Switch Back to Report View

> **IMPORTANT:** Click the **top bar-chart icon on the far-left edge** (**Report view**) BEFORE renaming `Page 1` or clicking **Insert -> Text box**. Do NOT stay in Model view.

---

## Step 4: Create DAX Measures (One Measure Per Click)

**Rules to avoid syntax errors:**
1. In the **Data** pane (right side), click the **target table** listed below, then click **Home -> New measure**.
2. Paste **ONE formula per `New measure` click** — never paste multiple formulas at once.
3. Always use straight quotes (`"..."`) if editing text, and verify closing parentheses `)`.

### Measures on Target Table: `purchase_orders_fact`

1. **Total POs**
   ```dax
   Total POs = COUNTROWS(purchase_orders_fact)
   ```
   *(Format: Whole number, comma separator)*

2. **Total PO Value**
   ```dax
   Total PO Value = SUM(purchase_orders_fact[po_value])
   ```
   *(Format: Currency, 2 decimals)*

3. **On-Time Rate %**
   ```dax
   On-Time Rate % = DIVIDE(SUM(purchase_orders_fact[is_on_time]), [Total POs], 0) * 100
   ```
   *(Format: Decimal number, 2 decimals — do NOT click the `%` icon because `* 100` is already in the formula)*

4. **In-Full Rate %**
   ```dax
   In-Full Rate % = DIVIDE(SUM(purchase_orders_fact[is_in_full]), [Total POs], 0) * 100
   ```
   *(Format: Decimal number, 2 decimals)*

5. **OTIF Rate %**
   ```dax
   OTIF Rate % = DIVIDE(SUM(purchase_orders_fact[is_otif]), [Total POs], 0) * 100
   ```
   *(Format: Decimal number, 2 decimals)*

6. **Avg Delay Days**
   ```dax
   Avg Delay Days = AVERAGE(purchase_orders_fact[delay_days])
   ```
   *(Format: Decimal number, 2 decimals)*

7. **Early Deliveries**
   ```dax
   Early Deliveries = SUM(purchase_orders_fact[is_early])
   ```
   *(Format: Whole number, comma separator)*

8. **Partial Shipments**
   ```dax
   Partial Shipments = [Total POs] - SUM(purchase_orders_fact[is_in_full])
   ```
   *(Format: Whole number, comma separator)*

9. **Supplier Score**
   ```dax
   Supplier Score = 0.5 * [OTIF Rate %] + 0.3 * [On-Time Rate %] + 0.2 * MAX(0, 100 - 10 * MAX(0, [Avg Delay Days]))
   ```
   *(Format: Decimal number, 2 decimals)*

### Measure on Target Table: `quarantine_deliveries`

10. **Quarantined Records**
    ```dax
    Quarantined Records = COUNTROWS(quarantine_deliveries)
    ```
    *(Format: Whole number)*

### Expected KPI Verification Values (Unfiltered)
Drop cards temporarily to confirm your numbers match Python & Oracle SQL 100%:
- **Total POs**: `4,708`
- **Total PO Value**: `308,359,650.00` (`308.36M`)
- **On-Time Rate %**: `80.06`
- **In-Full Rate %**: `91.55`
- **OTIF Rate %**: `73.92`
- **Avg Delay Days**: `0.52`
- **Early Deliveries**: `975`
- **Partial Shipments**: `398`
- **Supplier Score (Overall)**: `79.93` (and **Everest Electronics** = `92.49`)
- **Quarantined Records**: `120`

---

## Step 5: Build the 3 Dashboard Pages

> **GOLDEN RULE:** **ALWAYS click empty white space** on the canvas before clicking a new visual icon in the Visualizations pane! If an existing visual is selected, clicking another visual icon will **overwrite** it.

---

### Page 1: `Overview` (Rename `Page 1` -> `Overview`)

1. **Title Banner (`Insert -> Text box`)**
   - Text: `Supplier Delivery Performance Dashboard — Executive Overview`
2. **6 KPI Cards (`Card (123)` icon — place across top row)**
   - Card 1 Fields: `[Total POs]` (`4,708`)
   - Card 2 Fields: `[On-Time Rate %]` (`80.06`)
   - Card 3 Fields: `[In-Full Rate %]` (`91.55`)
   - Card 4 Fields: `[OTIF Rate %]` (`73.92`)
   - Card 5 Fields: `[Avg Delay Days]` (`0.52`)
   - Card 6 Fields: `[Total PO Value]` (`308.36M`)
3. **Supplier Ranking (`Clustered bar chart` icon — left half)**
   - **Y-axis**: `suppliers_clean[supplier_name]`
   - **X-axis**: `[Supplier Score]`
   - **Tooltips**: `[OTIF Rate %]`, `[On-Time Rate %]`, `[Avg Delay Days]`
   - Sort descending by `[Supplier Score]` (`...` -> Sort axis -> `Supplier Score` -> Sort descending).
4. **Category Reliability (`Clustered column chart` icon — top-right)**
   - **X-axis**: `items_clean[category]`
   - **Y-axis**: `[On-Time Rate %]`, `[In-Full Rate %]`, `[OTIF Rate %]`
5. **Monthly Delivery Trend (`Line chart` icon — bottom-right)**
   - **X-axis**: `purchase_orders_fact[order_date]`
   - **Y-axis**: `[On-Time Rate %]`, `[OTIF Rate %]`
   - **Expand Date Hierarchy to Year + Month:** Hover over the chart header and click the **forked downward arrows** icon (**"Expand all down one level in the hierarchy"**) twice so the X-axis shows `2025 January ... 2025 December` instead of only `2025`.
6. **3 Slicers (`Slicer` icon — place along top or right panel)**
   - **Slicer 1 (Region)**: Add `suppliers_clean[region]` -> click the **Slicer** icon (if it rendered as a plain Table, clicking the **Slicer** icon converts it to checkboxes) -> **Format visual -> Slicer settings -> Style: Vertical list**.
   - **Slicer 2 (Category)**: Add `items_clean[category]` -> click **Slicer** icon -> **Vertical list**.
   - **Slicer 3 (Order Date)**: Add `purchase_orders_fact[order_date]` -> click **Slicer** icon -> **Between** (date range slider).

---

### Page 2: `Supplier Drill-Down` (`+` New Page -> rename `Supplier Drill-Down`)

1. **Enable Drill-Through on This Page**
   - Click empty white space on Page 2.
   - In the **Visualizations** pane, scroll down to **Drill through -> Add drill-through fields here**.
   - Drag `suppliers_clean[region]` and `items_clean[category]` into that box. Power BI automatically adds a **Back** arrow button at top-left.
   - *(On Page 1, you can now right-click any Category column or Region slice -> **Drill through -> Supplier Drill-Down**.)*
2. **Supplier Hierarchy Matrix (`Matrix` icon — left half)**
   - **Rows** *(exact hierarchy order)*:
     1. `suppliers_clean[region]`
     2. `suppliers_clean[supplier_name]`
     3. `items_clean[category]`
   - **Columns**: *(Leave empty for row drill-down)*
   - **Values**: `[Total POs]`, `[On-Time Rate %]`, `[In-Full Rate %]`, `[OTIF Rate %]`, `[Avg Delay Days]`, `[Supplier Score]`
   - Use the `+` expand icons next to `East`, `North`, `South`, `West` to drill down into individual suppliers and categories.
3. **Supplier Risk Quadrant (`Scatter chart` icon — top-right)**
   - **Values**: `suppliers_clean[supplier_name]`
   - **X-axis**: `[Avg Delay Days]`
   - **Y-axis**: `[OTIF Rate %]`
   - **Legend**: `suppliers_clean[region]`
   - **Size**: `[Total PO Value]`
   - Turn **Category labels = On** under Format visual so supplier names appear beside bubbles.
4. **Regional Comparison (`Clustered column chart` icon — bottom-right)**
   - **X-axis**: `suppliers_clean[region]`
   - **Y-axis**: `[On-Time Rate %]`, `[In-Full Rate %]`, `[OTIF Rate %]`

---

### Page 3: `Data Quality` (`+` New Page -> rename `Data Quality`)

1. **Quarantine KPI Card (`Card (123)` icon — top-left)**
   - **Fields**: `[Quarantined Records]` (Expected: **`120`**)
2. **Cleaning & Audit Summary (`Insert -> Text box` — below Card)**
   - Paste this exact verified summary:
     ```text
     Data Quality & Cleaning Summary (FY 2025)
     - Raw PO rows loaded: 4,828 | Clean valid POs: 4,708 (97.51%)
     - Quarantined anomalies: 120 (Missing Delivery Date: 42, Duplicate PO ID: 28,
       Delivery Before Order Date: 18, Invalid Quantity: 16, Unknown Supplier/Item: 16)
     - Valid edge cases retained: 975 Early Deliveries (counted On-Time), 398 Partial Shipments
     - Independent pure-Python (csv.DictReader) & SQL check: 5/5 sample suppliers PASS
     ```
3. **Quarantine Reason Breakdown (`Clustered bar chart` icon — top-right)**
   - **Y-axis**: `quarantine_deliveries[quarantine_reason]`
   - **X-axis**: `[Quarantined Records]`
   - Turn **Data labels = On**.
4. **Full Quarantined Records Table (`Table` icon — bottom half)**
   - **Columns**: `audit_id`, `po_id`, `order_date`, `promised_date`, `actual_delivery_date`, `supplier_id`, `item_id`, `ordered_qty`, `received_qty`, `quarantine_reason` (all from `quarantine_deliveries`).
   - **CRITICAL:** For ID columns (`audit_id`, `po_id`, `supplier_id`, `item_id`), click the down-arrow beside each field in the **Columns** well and select **"Don't summarize"** so Power BI does not sum the IDs!

---

## Step 6: Save & Capture Screenshots

1. Save via **File -> Save As** -> **`Supplier_Delivery_Dashboard.pbix`** inside the project root folder (`HCL_project\`).
2. To capture clean canvas-only screenshots for your report, press **`Win + Shift + S`** and crop only the report canvas (hide side panes if desired):
   - **Overview**: check **1 slicer** (e.g., `East` or `Packaging`) to demonstrate dynamic filtering.
   - **Supplier Drill-Down**: expand **1 Matrix row** (e.g., `+ East`) to show supplier-level drill-down.
   - **Data Quality**: show the `120` card, summary box, quarantine-reason bar chart, and quarantined records table.
3. If you share your finished `.pbix` file later, we can inspect its archive (`unzip -l` and `page.json` display names) to confirm all pages and the `DataModel` are intact, and place it in the workspace root.
