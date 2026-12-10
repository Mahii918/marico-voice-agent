from load_data import retailers, preferences


def get_retailer(retailer_id):

    retailer = retailers[
        retailers["Retailer_ID"] == retailer_id
    ]

    preference = preferences[
        preferences["Retailer_ID"] == retailer_id
    ]

    if retailer.empty or preference.empty:
        return None

    profile = retailer.iloc[0].to_dict()

    profile.update(preference.iloc[0].to_dict())

    return profile


def can_call(retailer_id):

    profile = get_retailer(retailer_id)

    if profile is None:
        return False

    return str(profile["Do_Not_Call_Flag"]).strip().lower() == "no"


if __name__ == "__main__":

    retailer_id = input("Enter Retailer ID: ").strip().upper()

    profile = get_retailer(retailer_id)

    if profile is None:
        print("Retailer not found")

    else:
        for key, value in profile.items():
            print(f"{key}: {value}")

        print("\nAllowed to call:", can_call(retailer_id))