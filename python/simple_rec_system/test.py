import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer

# 1. BEFORE: Our raw dataset (3 movies with messy text descriptions)
data = {
    "title": ["The Matrix", "Ex Machina", "Superbad"],
    "description": [
        "A computer hacker fights evil machines in a virtual reality world",
        "A young programmer tests an intelligent humanoid machine",
        "Two high school friends throw a wild party before college",
    ],
}
df = pd.DataFrame(data)

print("=== 1. BEFORE (Raw Text) ===")
print(df)
print("\n")

# 2. RUN THE VECTORIZER
# stop_words='english' removes boring words like 'a', 'in', 'an', 'two'
tfidf = TfidfVectorizer(stop_words="english")
tfidf_matrix = tfidf.fit_transform(df["description"])

print(tfidf_matrix)

# 3. AFTER: Convert the hidden math matrix back into a readable pandas table!
# get_feature_names_out() grabs the vocabulary words for our column headers
vocab_words = tfidf.get_feature_names_out()
matrix_df = pd.DataFrame(
    tfidf_matrix.toarray().round(2),  # Round to 2 decimal places so it's readable
    index=df["title"],
    columns=vocab_words,
)

print("=== 2. AFTER (The TF-IDF Matrix) ===")
print(matrix_df)
