import pandas as pd

file_path = "data/Marico_Synthetic_Data.xlsx"

data = pd.read_excel(file_path, sheet_name=None)

retailers = data["Retailer_Master"]
preferences = data["Retailer_Preferences"]
products = data["Product_Master"]
purchase_history = data["Purchase_History"]
inventory = data["Distributor_Inventory"]
scenarios = data["Call_Scenarios"]