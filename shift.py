import os
import datetime as dt
import pandas as pd
import tkinter as tk
from tkinter import messagebox

# --- Folder Paths ---
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data_store")
OUT_DIR = os.path.join(BASE_DIR, "shift_plans")
os.makedirs(OUT_DIR, exist_ok=True)

# --- Load CSV Helper ---
def load_csv(file_name, required_cols=None):
    path = os.path.join(DATA_DIR, file_name)
    if not os.path.exists(path):
        messagebox.showerror("Missing File", f"{file_name} not found in data_store/")
        return None
    df = pd.read_csv(path)
    if required_cols:
        for col in required_cols:
            if col not in df.columns:
                messagebox.showerror("Bad File", f"{file_name} is missing column: {col}")
                return None
    print(f"Loaded {file_name}, shape={df.shape}")
    return df

# --- Load All Data ---
zones = load_csv("zone_details.csv", ["Zone_No","Zone_Name","No_of_Inspectors"])
areas = load_csv("area_details.csv", ["Area_No","Area_Name","Zone_Name"])
supervisors = load_csv("supervisor_details.csv", ["Supervisor_Id","Supervisor_Name","WeeklyOff_Balance","CL_Balance","SL_Count"])
inspectors = load_csv("inspector_details.csv", ["Inspector_ID","Inspector_Name","Supervisor_Name","Zone_Name","Status","WeeklyOff_Balance","CL_Balance","SL_Count"])
leaves = load_csv("leave_details.csv", ["Emp_ID","Emp_Name","Leave_reasons","Leave_star_date","Leave_end_date","Leave_status"])
ideal = load_csv("ideal_shift_plan.csv", ["Inspector_ID","Inspector_Name","Area_Name","Zone_Name","Supervisor_Name","Status"])

# --- Apply Leaves and Update Balances ---
def apply_leaves(plan_date, inspectors_df, supervisors_df, leaves_df):
    leaves_df["Leave_star_date"] = pd.to_datetime(leaves_df["Leave_star_date"]).dt.date
    leaves_df["Leave_end_date"] = pd.to_datetime(leaves_df["Leave_end_date"]).dt.date
    active_leaves = leaves_df[
        (leaves_df["Leave_star_date"] <= plan_date) &
        (leaves_df["Leave_end_date"] >= plan_date) &
        (leaves_df["Leave_status"].str.lower() == "approved")
    ]

    for _, row in active_leaves.iterrows():
        emp_id = row["Emp_ID"]
        reason = row["Leave_reasons"]

        # Update Inspectors
        if emp_id in inspectors_df["Inspector_ID"].values:
            if reason.lower() == "weeklyoff":
                inspectors_df.loc[inspectors_df["Inspector_ID"]==emp_id, "WeeklyOff_Balance"] -= 1
            elif reason.lower() == "casualleave":
                inspectors_df.loc[inspectors_df["Inspector_ID"]==emp_id, "CL_Balance"] -= 1
            elif reason.lower() in ["sickleave","medicalleave"]:
                inspectors_df.loc[inspectors_df["Inspector_ID"]==emp_id, "SL_Count"] += 1
            inspectors_df.loc[inspectors_df["Inspector_ID"]==emp_id, "Status"] = "On Leave"

        # Update Supervisors
        if emp_id in supervisors_df["Supervisor_Id"].values:
            if reason.lower() == "weeklyoff":
                supervisors_df.loc[supervisors_df["Supervisor_Id"]==emp_id, "WeeklyOff_Balance"] -= 1
            elif reason.lower() == "casualleave":
                supervisors_df.loc[supervisors_df["Supervisor_Id"]==emp_id, "CL_Balance"] -= 1
            elif reason.lower() in ["sickleave","medicalleave"]:
                supervisors_df.loc[supervisors_df["Supervisor_Id"]==emp_id, "SL_Count"] += 1

    return inspectors_df, supervisors_df

# --- Generate Tomorrow Shift Plan ---
def generate_plan():
    tomorrow = dt.date.today() + dt.timedelta(days=1)
    global inspectors, supervisors

    # Apply leaves
    inspectors, supervisors = apply_leaves(tomorrow, inspectors, supervisors, leaves)

    # Prepare available inspectors
    available = inspectors[inspectors["Status"].str.lower() != "on leave"]

    plan_rows = []
    for _, area in areas.iterrows():
        area_name = area["Area_Name"]
        zone_name = area["Zone_Name"]

        # Ideal count from ideal_shift_plan.csv (if exists)
        ideal_count = ideal[ideal["Area_Name"]==area_name].shape[0]
        assign_count = min(len(available[available["Zone_Name"]==zone_name]), ideal_count or 1)

        candidates = available[available["Zone_Name"]==zone_name].sample(n=assign_count, replace=False) if assign_count>0 else pd.DataFrame()
        for _, ins in candidates.iterrows():
            plan_rows.append({
                "Date": tomorrow,
                "Zone_Name": zone_name,
                "Area_Name": area_name,
                "Inspector_ID": ins["Inspector_ID"],
                "Inspector_Name": ins["Inspector_Name"],
                "Supervisor_Name": ins["Supervisor_Name"],
                "Status": "On Duty"
            })
        # Remove assigned from available
        available = available.drop(candidates.index)

    plan_df = pd.DataFrame(plan_rows)
    out_path = os.path.join(OUT_DIR, f"shift_plan_{tomorrow}.csv")
    plan_df.to_csv(out_path, index=False)
    print(plan_df.head(20))
    messagebox.showinfo("Success", f"Shift plan for {tomorrow} saved!\n{out_path}")

# --- GUI ---
root = tk.Tk()
root.title("Shift Planner (Tomorrow Only)")
root.geometry("450x250")

label = tk.Label(root, text="Shift Planner", font=("Arial", 16))
label.pack(pady=20)

btn_generate = tk.Button(root, text="Generate Tomorrow's Plan", command=generate_plan, bg="green", fg="white", width=25)
btn_generate.pack(pady=10)

btn_exit = tk.Button(root, text="Exit", command=root.quit, bg="red", fg="white", width=25)
btn_exit.pack(pady=10)

root.mainloop()

if __name__ == "__main__":
    # Initialize GUI and start mainloop here
    root.mainloop()
    