import pandas as pd 

# table with series_id (activity code) and times
times_df = pd.read_excel("AverageActivityTimes.xlsx", skiprows = 3)
times_df.columns = ["SeriesID", "average_hours"]
# print(times_df.head())


# lookup table 
series_id_df = pd.read_csv("tu.series", sep="\t", dtype = str)

# rename columns and only use the 2 columns needed for series ID lookup
series_id_df = series_id_df.rename(columns = {series_id_df.columns[0]: "series_id", "series_title":"activity_title"})
series_id_df = series_id_df[["series_id", "activity_title"]]

# clean series_id column to remove whitespaces
series_id_df["series_id"] = series_id_df["series_id"].str.strip()
# print(series_id_df.head())


# generate table of activity name, average hours per activity
final_df = pd.merge(times_df, series_id_df, how="left", left_on="SeriesID", right_on="series_id")
final_df["activity_title"] = final_df["activity_title"].str.extract(r" - (.*?),")
final_df = final_df[["activity_title", "average_hours"]]
print(final_df)


# export the dataframe as sentences that can be used by the RAG model

with open("atus_activity_reference.txt", "w", encoding="utf-8") as f:
    f.write("American Time Use Survey (ATUS)\n")
    f.write("Population: Participants aged 18 and over\n")
    f.write("Metric: Average hours spent per day in 2025\n\n")

    for _, row in final_df.iterrows():
        f.write(
            f"Activity: {row['activity_title']}\n"
            f"Average hours per day: {row['average_hours']}\n\n"
        )