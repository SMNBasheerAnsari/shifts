import os
import datetime as dt
import pandas as pd
import tkinter as tk
from tkinter import messagebox
import tkinter.ttk as ttk
from shift import apply_leaves, generate_plan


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


# --- Display DataFrame in Treeview ---
def display_dataframe(df, window_title):
    if df is None:
        return
    window = tk.Toplevel(root)
    window.title(window_title)
    window.geometry("700x400")
    
    frame = tk.Frame(window)
    frame.pack(expand=True, fill='both')
    
    tree = ttk.Treeview(frame, show='headings')
    tree.pack(side='left', expand=True, fill='both')
    
    # Scrollbars
    vsb = ttk.Scrollbar(frame, orient="vertical", command=tree.yview)
    vsb.pack(side='right', fill='y')
    hsb = ttk.Scrollbar(window, orient="horizontal", command=tree.xview)
    hsb.pack(side='bottom', fill='x')
    
    tree.configure(yscrollcommand=vsb.set, xscrollcommand=hsb.set)
    
    # Define columns
    tree["columns"] = list(df.columns)
    for col in df.columns:
        tree.heading(col, text=col)
        tree.column(col, width=max(100, min(200, max(df[col].astype(str).map(len).max() * 10, 100))), anchor='w')
    
    # Insert rows
    for _, row in df.iterrows():
        tree.insert("", "end", values=list(row))


# --- Functions to show each detail window ---
def show_zone_details():
    display_dataframe(zones, "Zone Details")

def show_inspector_details():
    display_dataframe(inspectors, "Inspector Details")
    
def show_supervisor_details():
    display_dataframe(supervisors, "Supervisor Details")
    
def show_area_details():
    display_dataframe(areas, "Area Details")


# --- Generate plan button handler ---
def on_generate():
    required_dfs = [inspectors, supervisors, leaves, areas, ideal]
    if any(df is None for df in required_dfs):
        messagebox.showerror("Error", "Missing or invalid data files. Cannot generate plan.")
        return

    out_path, plan_df = generate_plan(inspectors, supervisors, leaves, areas, ideal, OUT_DIR)

    messagebox.showinfo("Success", f"Shift plan for tomorrow saved!\n{out_path}")

    display_dataframe(plan_df, "Tomorrow's Shift Plan")


# --- GUI Setup ---
root = tk.Tk()
root.title("Shift Planner (Tomorrow Only)")
root.geometry("450x460")


label = tk.Label(root, text="Shift Planner", font=("Arial", 16))
label.pack(pady=20)


btn_generate = tk.Button(root, text="Generate Tomorrow's Plan", bg="green", fg="white", width=25)
btn_generate.pack(pady=10)
btn_generate.config(command=on_generate)


btn_zone = tk.Button(root, text="Show Zone Details", command=show_zone_details, bg="blue", fg="white", width=25)
btn_zone.pack(pady=5)


btn_inspector = tk.Button(root, text="Show Inspector Details", command=show_inspector_details, bg="blue", fg="white", width=25)
btn_inspector.pack(pady=5)


btn_supervisor = tk.Button(root, text="Show Supervisor Details", command=show_supervisor_details, bg="blue", fg="white", width=25)
btn_supervisor.pack(pady=5)


btn_area = tk.Button(root, text="Show Area Details", command=show_area_details, bg="blue", fg="white", width=25)
btn_area.pack(pady=5)


btn_exit = tk.Button(root, text="Exit", command=root.quit, bg="red", fg="white", width=25)
btn_exit.pack(pady=10)


root.mainloop()


if __name__ == "__main__":
    # Initialize GUI and start mainloop here
    root.mainloop()
    