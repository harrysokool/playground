from preprocessing import load_data
from recommender import create_tfidf_matrix, create_similarity_matrix, recommend_movie

df = load_data()

tfidf_matrix, vectorizer = create_tfidf_matrix(df["content"])


similarity_matrix = create_similarity_matrix(tfidf_matrix)


print(recommend_movie("Movie 1", df, similarity_matrix))
