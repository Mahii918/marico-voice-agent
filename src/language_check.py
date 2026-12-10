from load_data import retailers, preferences
from retailer import can_call


print("\nLANGUAGE DISTRIBUTION\n")

print(
    preferences["Preferred_Language"]
    .value_counts()
    .to_string()
)


print("\nELIGIBLE RETAILERS BY LANGUAGE\n")

languages = preferences["Preferred_Language"].unique()

for language in languages:

    rows = preferences[
        preferences["Preferred_Language"] == language
    ]

    eligible = []

    for _, row in rows.iterrows():

        retailer_id = row["Retailer_ID"]

        if can_call(retailer_id):

            eligible.append(retailer_id)

    print(f"\nLanguage: {language}")

    print(f"Total retailers: {len(rows)}")

    print(f"Eligible retailers: {len(eligible)}")

    print(f"Sample retailer IDs: {eligible[:3]}")