import pandas as pd


def load_data():
    df = pd.read_csv("data/movie_data.csv")

    df["content"] = (
        df["genres"] + " " + df["director"] + " " + df["cast"] + " " + df["keywords"]
    )

    return df
