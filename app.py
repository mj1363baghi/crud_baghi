import streamlit as st
import pandas as pd
import os

# --- CONFIGURATION & CONSTANTS ---
USER_FILE = "users.xlsx"
POST_FILE = "posts.xlsx"

st.set_page_config(page_title="Twipy Web Edition", layout="wide")

# --- HELPER FUNCTIONS ---
def load_data(file_path, columns):
    if os.path.exists(file_path):
        return pd.read_excel(file_path)
    else:
        return pd.DataFrame(columns=columns)

def save_data(df, file_path):
    df.to_excel(file_path, index=False)

# --- INITIALIZE SESSION STATE ---
if 'logged_in_user' not in st.session_state:
    st.session_state.logged_in_user = None
if 'users_df' not in st.session_state:
    st.session_state.users_df = load_data(USER_FILE, ["fullname", "username", "password"])
if 'posts_df' not in st.session_state:
    st.session_state.posts_df = load_data(POST_FILE, ["id", "author", "description"])

# --- UI COMPONENTS ---
st.title("📱 Twipy Web Edition (Secure CRUD)")

# --- SIDEBAR: AUTHENTICATION ---
with st.sidebar:
    st.header("🔐 Authentication")
    
    if st.session_state.logged_in_user is None:
        mode = st.radio("Mode", ["Login", "Register"])
        
        if mode == "Login":
            u = st.text_input("Username")
            p = st.text_input("Password", type="password")
            if st.button("Login"):
                user_match = st.session_state.users_df[
                    (st.session_state.users_df['username'] == u) & 
                    (st.session_state.users_df['password'] == p)
                ]
                if not user_match.empty:
                    st.session_state.logged_in_user = u
                    st.success(f"Welcome, {u}!")
                    st.rerun()
                else:
                    st.error("Invalid username or password")
        
        else:  # Register
            fn = st.text_input("Full Name")
            un = st.text_input("Username")
            pw = st.text_input("Password", type="password")
            if st.button("Register"):
                if un and pw:
                    # Check if username already exists
                    if un in st.session_state.users_df['username'].values:
                        st.error("Username already exists!")
                    else:
                        new_user = pd.DataFrame([[fn, un, pw]], columns=["fullname", "username", "password"])
                        st.session_state.users_df = pd.concat([st.session_state.users_df, new_user], ignore_index=True)
                        save_data(st.session_state.users_df, USER_FILE)
                        st.success("User registered! Please login.")
                else:
                    st.warning("Please fill all fields")
    else:
        st.write(f"Logged in as: **{st.session_state.logged_in_user}**")
        if st.button("Logout"):
            st.session_state.logged_in_user = None
            st.rerun()

# --- MAIN CONTENT AREA ---
if st.session_state.logged_in_user:
    tab1, tab2, tab3 = st.tabs(["📝 Create Post", "📖 Read Posts", "🗑️ Manage Posts"])

    # TAB 1: CREATE POST
    with tab1:
        st.subheader("Create a new post")
        desc = st.text_area("What's on your mind?")
        if st.button("Post it!"):
            if desc:
                # Safe ID generation
                new_id = int(st.session_state.posts_df['id'].max() + 1) if not st.session_state.posts_df.empty else 1
                new_post = pd.DataFrame([[new_id, st.session_state.logged_in_user, desc]], 
                                        columns=["id", "author", "description"])
                st.session_state.posts_df = pd.concat([st.session_state.posts_df, new_post], ignore_index=True)
                save_data(st.session_state.posts_df, POST_FILE)
                st.success("Post created successfully!")
            else:
                st.warning("Description cannot be empty.")

    # TAB 2: READ POSTS
    with tab2:
        st.subheader("All Posts (Public Feed)")
        if not st.session_state.posts_df.empty:
            st.dataframe(st.session_state.posts_df, use_container_width=True)
        else:
            st.info("No posts found.")

    # TAB 3: MANAGE POSTS (Secure Update/Delete)
    with tab3:
        st.subheader("Manage your posts")
        user_posts = st.session_state.posts_df[st.session_state.posts_df['author'] == st.session_state.logged_in_user]
        
        if not user_posts.empty:
            selected_post_id = st.selectbox("Select Post ID to manage", user_posts['id'].tolist())
            
            # Fetch current description safely
            current_desc = st.session_state.posts_df.loc[st.session_state.posts_df['id'] == selected_post_id, 'description'].values[0]
            
            col1, col2 = st.columns(2)
            
            with col1:
                st.write("--- **Update Post** ---")
                new_desc = st.text_input("Edit description", value=current_desc)
                if st.button("Update Post"):
                    # Security check: verify ownership before updating
                    post_row = st.session_state.posts_df[st.session_state.posts_df['id'] == selected_post_id]
                    if not post_row.empty and post_row['author'].values[0] == st.session_state.logged_in_user:
                        st.session_state.posts_df.loc[st.session_state.posts_df['id'] == selected_post_id, 'description'] = new_desc
                        save_data(st.session_state.posts_df, POST_FILE)
                        st.success("Post updated!")
                        st.rerun()
                    else:
                        st.error("Permission denied: You do not own this post!")

            with col2:
                st.write("--- **Delete Post** ---")
                if st.button("Delete this post", type="primary"):
                    # Security check: verify ownership before deleting
                    post_row = st.session_state.posts_df[st.session_state.posts_df['id'] == selected_post_id]
                    if not post_row.empty and post_row['author'].values[0] == st.session_state.logged_in_user:
                        st.session_state.posts_df = st.session_state.posts_df[st.session_state.posts_df['id'] != selected_post_id]
                        save_data(st.session_state.posts_df, POST_FILE)
                        st.error("Post deleted.")
                        st.rerun()
                    else:
                        st.error("Permission denied: You do not own this post!")
        else:
            st.info("You have no posts to manage.")

else:
    st.info("👋 Please login or register from the sidebar to start using Twipy.")
    
    # Public Feed for Guests
    st.subheader("📢 Public Feed (Guest View)")
    if not st.session_state.posts_df.empty:
        st.table(st.session_state.posts_df[['author', 'description']])
    else:
        st.write("No posts available yet.")
