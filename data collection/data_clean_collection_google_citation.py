# Import necessary libraries
from google.colab import drive
import pandas as pd
import requests
from bs4 import BeautifulSoup
import os
import time
!pip install python-Levenshtein
!pip install google-search-results
from Levenshtein import distance as levenshtein_distance
from serpapi import GoogleSearch

# Mount Google Drive to access files
drive.mount('/content/drive')

# Define the folder path
folder_path = '/content/drive/MyDrive/Research/ICML_2023_Ranking_Citation/Raw_Data/'

output_path = '/content/drive/MyDrive/Research/ICML_2023_Ranking_Citation/Final_Data/'

# Load df_rank from Google Drive
file_path_df_rank = os.path.join(folder_path, 'citation_with_rank_cleaned.csv')
df_rank = pd.read_csv(file_path_df_rank)

# df_rank = df_rank[:10]

df_rank['title']

len(df_rank['submission_id'].unique())

import os
import time
import pandas as pd
from Levenshtein import distance as levenshtein_distance
from serpapi import GoogleSearch

# Function to fetch title and citation count from Google Scholar using SerpAPI
def get_title_and_citation(title):
    """Fetch title and citation count using SerpAPI."""
    api_key = os.getenv("SERPAPI_KEY", "xxx")  # Replace or set as an environment variable
    if not api_key:
        print("Error: SerpAPI key not provided.")
        return {"title": "Need_Check", "citation": "Need_Check"}

    params = {
        "engine": "google_scholar",
        "q": title,
        "api_key": api_key
    }

    try:
        search = GoogleSearch(params)
        results = search.get_dict()

        if "error" in results:
            print(f"Error fetching data for title '{title}': {results['error']}")
            return {"title": "Need_Check", "citation": "Need_Check"}

        # Extract the first result
        first_result = results.get('organic_results', [{}])[0]
        paper_title = first_result.get('title', "Need_Check")
        citation_info = first_result.get('inline_links', {}).get('cited_by', {}).get('total', "Need_Check")

        return {"title": paper_title, "citation": citation_info}
    except Exception as e:
        print(f"Unexpected error fetching data for '{title}': {e}")
        return {"title": "Need_Check", "citation": "Need_Check"}

# Generate a unique list of titles
title_list = df_rank['title'].dropna().unique().tolist()  # Drop any NaN values
print(f"Total number of submissions: {len(title_list)}")

# Initialize title_info_dict
title_info_dict = {title: {'title': "Need_Check", 'citation': "Need_Check"} for title in title_list}

# Process each title up to 5 attempts
max_attempts = 5
for attempt in range(max_attempts):
    print(f"Attempt {attempt + 1}/{max_attempts}")
    need_check_titles = [title for title, info in title_info_dict.items() if info['citation'] == "Need_Check"]

    if not need_check_titles:
        print("All titles have been successfully updated.")
        break

    for title in need_check_titles:
        paper_info = get_title_and_citation(title)

        # Step 2.3: Check Levenshtein distance
        original_title_str = title.replace(" ", "").lower()
        fetched_title_str = paper_info['title'].replace(" ", "").lower()

        print(f"Original Title: {original_title_str}")
        print(f"Fetched Title: {fetched_title_str}")


        title_distance = levenshtein_distance(original_title_str, fetched_title_str)
        if title_distance < 20:
            title_info_dict[title] = paper_info
        else:
            print(f"Title distance too high for '{title}': {title_distance}")

        # Optional delay to avoid hitting rate limits
        time.sleep(1)
        print("-" * 40)

    remaining_need_check = sum(1 for info in title_info_dict.values() if info['citation'] == "Need_Check")
    print(f"Remaining titles with 'citation': 'Need_Check': {remaining_need_check}")
    if remaining_need_check == 0:
        break

# Step 2.5: Set 'citation' to 0 for specific cases
for title, info in title_info_dict.items():
    if info['title'] != "Need_Check" and info['citation'] == "Need_Check":
        title_info_dict[title]['citation'] = 0

# Final output to DataFrame
df_rank['google_citation_list'] = df_rank['title'].map(lambda t: title_info_dict[t]['citation'])
df_rank['google_titles'] = df_rank['title'].map(lambda t: title_info_dict[t]['title'])

# Save the updated DataFrame to a CSV file
output_file_path = os.path.join(output_path, 'google_citation_with_rank_final.csv')
df_rank.to_csv(output_file_path, index=False)
print(f"df_rank has been saved to {output_file_path}")

"""## Post processing"""

# Define the file path for the new file
output_file_path = os.path.join(output_path, 'google_citation_with_rank_final.csv')

df_rank = pd.read_csv(output_file_path)
print(len(df_rank['submission_id'].unique()))
print(len(df_rank['author_id'].unique()))

df_rank = df_rank.drop_duplicates(subset=['submission_id', 'author_id'])
print(len(df_rank['submission_id'].unique()))

# Filter out rows where 'semantic_citation' is 'Need_Check'
df_filtered = df_rank[df_rank['google_citation_list'] != 'Need_Check']
print(len(df_filtered['submission_id'].unique()))
print(len(df_filtered['author_id'].unique()))

# We use `size()` to count the number of submissions per author, then filter those with count > 1
authors_with_multiple_submissions = df_filtered.groupby('author_id').filter(lambda x: len(x) > 1)
print(len(authors_with_multiple_submissions['author_id'].unique()))
print(len(authors_with_multiple_submissions['submission_id'].unique()))

# Step 6: Initialize an empty dictionary to store rank and citation lists for each author
author_data = {}

# Step 7: Populate the author_data dictionary with rank and citation lists
for author_id, group in authors_with_multiple_submissions.groupby('author_id'):
    rank_list = group['rank'].tolist()
    citation_list = group['google_citation_list'].tolist()
    author_data[author_id] = (rank_list, citation_list)

# Create a set of author IDs with multiple submissions
authors_with_multiple_ids = set(authors_with_multiple_submissions['author_id'].unique())

# Filter the DataFrame to retain only rows with authors in authors_with_multiple_ids
df_filtered_2 = df_filtered[df_filtered['author_id'].isin(authors_with_multiple_ids)]

# Identify and print authors who were deleted
deleted_authors = set(df_filtered['author_id'].unique()) - authors_with_multiple_ids
print("Deleted authors:", deleted_authors)

final_output_path = os.path.join(output_path, 'google_citation_with_rank_final_2.csv')
# Save the DataFrame to the specified path
df_filtered_2.to_csv(final_output_path, index=False)