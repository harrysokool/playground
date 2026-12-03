from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity


def create_tfidf_matrix(df):
    vectorizer = TfidfVectorizer()

    tfidf_matrix = vectorizer.fit_transform(df)

    return tfidf_matrix, vectorizer


def create_similarity_matrix(tfidf_matrix):
    return cosine_similarity(tfidf_matrix)


def recommend_movie(movie, df, similarity_matrix):
    # first grab our target movie vector
    movie_exist = df[df["title"] == movie]

    if movie_exist.empty:
        return []

    movie_index = movie_exist.index[0]

    similarity_scores = list(enumerate(similarity_matrix[movie_index]))

    similarity_scores.sort(key=lambda x: x[1], reverse=True)

    recs = similarity_scores[1:6]

    res = []
    for other_movie_idx, score in recs:
        other_movie_name = df.iloc[other_movie_idx]["title"]
        res.append(other_movie_name)

    return res
