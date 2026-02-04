import streamlit as st
import pickle
import pandas as pd
import requests

# =================================================
# PAGE CONFIG
# =================================================
st.set_page_config(
    page_title="Movie Recommender",
    layout="wide"
)

# =================================================
# CONSTANTS
# =================================================
TMDB_API_KEY = "5a1255155fdee4881c47738a682fe4e6"
IMAGE_BASE_URL = "https://image.tmdb.org/t/p/w200"

PLACEHOLDER_POSTER = "https://via.placeholder.com/300x450?text=No+Poster"

# =================================================
# LOAD DATA
# =================================================
@st.cache_data
def load_data():
    movies = pickle.load(open("movies.pkl", "rb"))
    similarity = pickle.load(open("similarity.pkl", "rb"))
    return movies, similarity

movies, similarity = load_data()
movies["title_lower"] = movies["title"].str.lower()

# =================================================
# POSTER FETCH (SAFE + FAST + CACHED)
# =================================================
@st.cache_data(show_spinner=False)
def fetch_poster(movie_id, title):
    try:
        # 1️⃣ Try exact movie ID first
        url = (
            f"https://api.themoviedb.org/3/movie/{movie_id}"
            f"?api_key={TMDB_API_KEY}&language=en-US"
        )
        response = requests.get(url, timeout=5)

        if response.status_code == 200:
            data = response.json()
            if data.get("poster_path"):
                return IMAGE_BASE_URL + data["poster_path"]

        # 2️⃣ Title-based smart search (TOP 5 results)
        search_url = (
            f"https://api.themoviedb.org/3/search/movie"
            f"?api_key={TMDB_API_KEY}&query={title}&include_adult=false"
        )
        search_response = requests.get(search_url, timeout=5)

        if search_response.status_code == 200:
            results = search_response.json().get("results", [])[:5]

            title_lower = title.lower()

            for movie in results:
                tmdb_title = movie.get("title", "").lower()
                poster = movie.get("poster_path")

                # ✅ Best title match
                if poster and (
                    title_lower == tmdb_title
                    or title_lower in tmdb_title
                    or tmdb_title in title_lower
                ):
                    return IMAGE_BASE_URL + poster

            # 3️⃣ Fallback: any poster from top results
            for movie in results:
                if movie.get("poster_path"):
                    return IMAGE_BASE_URL + movie["poster_path"]

        # 4️⃣ Absolute fallback
        return PLACEHOLDER_POSTER

    except Exception:
        return PLACEHOLDER_POSTER


# =================================================
# RECOMMEND FUNCTION
# =================================================
def recommend(movie_name):
    movie_name = movie_name.lower()

    if movie_name not in movies["title_lower"].values:
        return []

    index = movies[movies["title_lower"] == movie_name].index[0]
    distances = similarity[index]

    movie_indices = sorted(
        list(enumerate(distances)),
        key=lambda x: x[1],
        reverse=True
    )[1:6]

    recommendations = []

    for i in movie_indices:
        movie_row = movies.iloc[i[0]]
        poster = fetch_poster(movie_row.movie_id, movie_row.title)



        recommendations.append({
            "title": movie_row.title,
            "poster": poster
        })

    return recommendations

# =================================================
# UI HEADER
# =================================================
st.markdown("""
<h1 style="text-align:center;">🍿 Movie Recommendation System 🍿</h1>
<p style="text-align:center; color:#9ca3af;">
Search any movie and get recommendations similar to it!
</p>
""", unsafe_allow_html=True)

st.markdown("<br>", unsafe_allow_html=True)

# =================================================
# SEARCH BAR (GOOGLE STYLE)
# =================================================
selected_movie = st.selectbox(
    "🔍 Search for a movie",
    movies["title"],
    index=None,
    placeholder="Type movie name..."
)

# =================================================
# RECOMMENDATION DISPLAY
# =================================================
if selected_movie:
    with st.spinner("Fetching recommendations..."):
        results = recommend(selected_movie)

    if results:
        st.markdown("---")
        st.subheader(f"📽️ Movies similar to **{selected_movie}**")

        cols = st.columns(5)

        for col, movie in zip(cols, results):
            with col:
                st.image(
                    movie["poster"],
                    use_container_width=True
                )
                st.caption(movie["title"])
    else:
        st.warning("No recommendations found.")
