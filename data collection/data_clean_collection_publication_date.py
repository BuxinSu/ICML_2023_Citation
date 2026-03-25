# Import necessary libraries
from google.colab import drive
import pandas as pd
import requests
from bs4 import BeautifulSoup
import os
import time
!pip install python-Levenshtein
from Levenshtein import distance as levenshtein_distance
from datetime import datetime

# Mount Google Drive to access files
drive.mount('/content/drive')

# Define the file name
file_name = 'citation_with_rank_final_4.csv'

# Define the folder path
folder_path = '/content/drive/MyDrive/Research/ICML_2023_Ranking_Citation/Final_Data'

# Ensure the folder exists (this will not create it, just checks if it exists)
if os.path.exists(folder_path):
    print(f"Folder '{folder_path}' is accessible.")
else:
    print(f"Folder '{folder_path}' does not exist.")

file_path = os.path.join(folder_path, file_name)

# Read the CSV file
df_rank = pd.read_csv(file_path)

# df_rank['title']

len(df_rank['submission_id'].unique())

# Base URLs and headers for the Semantic Scholar API
BASE_URL_SEARCH = "https://api.semanticscholar.org/graph/v1/paper/search"
BASE_URL_CITATIONS = "https://api.semanticscholar.org/graph/v1/paper/{paper_id}/citations"
API_KEY = "xxx"  # Replace with your actual API key
HEADERS = {"x-api-key": API_KEY}

# Updated function to fetch the publication date for a given title
def get_publication_date_for_title(title):
    try:
        # Search for the paper to get its metadata
        response = requests.get(
            BASE_URL_SEARCH,
            headers=HEADERS,
            params={
                'query': title,
                'fields': 'title,authors,paperId,publicationDate'
            }
        )
        time.sleep(1)  # Respect rate limit

        if response.status_code == 200:
            data = response.json().get('data', [])

            # Check if data is empty
            if not data:
                return {'title': "Need_Check", 'authors': ["Need_Check"], 'publication_date': ["Need_Check"]}

            paper_info = data[0]
            paper_title = paper_info.get('title', 'N/A')
            authors = [author['name'] for author in paper_info.get('authors', [])]
            publication_date = paper_info.get('publicationDate', "Need_Check")

            return {
                'title': paper_title,
                'authors': authors,
                'publication_date': publication_date
            }
        else:
            return {'title': "Need_Check", 'authors': ["Need_Check"], 'publication_date': ["Need_Check"]}
    except Exception as e:
        print(f"Error for title '{title}': {e}")
        return {'title': "Need_Check", 'authors': ["Need_Check"], 'publication_date': ["Need_Check"]}

get_publication_date_for_title('Unified Enhancement of Privacy Bounds for Mixture Mechanisms via f-Differential Privacy')

# Generate a unique list of titles from df_rank
title_list = df_rank['title'].unique().tolist()
print(f"Total number of submissions: {len(title_list)}")

# Initialize title_info_dict with "Need_Check" for each title
title_info_dict = {title: {'title': "Need_Check", 'authors': ["Need_Check"], 'publication_date': ["Need_Check"]} for title in title_list}

# Adjust the retry loop to handle publication dates
for attempt in range(5):
    need_check_titles = [title for title, info in title_info_dict.items() if info['publication_date'] == ["Need_Check"]]

    if not need_check_titles:
        print("All titles have been successfully updated.")
        break

    for title in need_check_titles:
        paper_info = get_publication_date_for_title(title)

        # Get 'author_full_names' and 'title' from df_rank for comparison
        author_full_names = df_rank[df_rank['title'] == title]['author_full_names'].iloc[0]
        original_title = df_rank[df_rank['title'] == title]['title'].iloc[0]

        # Clean and concatenate author names and titles into single strings
        semantic_authors_str = "".join(paper_info['authors']).replace(" ", "")
        author_full_names_str = "".join(author_full_names).replace(" ", "")
        semantic_title_str = paper_info['title'].replace(" ", "")
        original_title_str = original_title.replace(" ", "")

        # Calculate Levenshtein distances
        authors_distance = levenshtein_distance(semantic_authors_str, author_full_names_str)
        title_distance = levenshtein_distance(semantic_title_str, original_title_str)

        # Check if distances are within acceptable range
        if (authors_distance <= 20 and title_distance <= 20) or title_distance == 0:
            title_info_dict[title] = paper_info
        else:
            title_info_dict[title] = {'title': paper_info['title'], 'authors': paper_info['authors'], 'publication_date': ["Need_Check"]}

    # Optional delay
    time.sleep(2)

    remaining_need_check = sum(1 for info in title_info_dict.values() if info['publication_date'] == ["Need_Check"])
    print(f"After attempt {attempt + 1}, {remaining_need_check} titles remain with 'publication_date': 'Need_Check'.")

# Final output to DataFrame
df_rank['semantic_publication_date'] = df_rank['title'].map(lambda t: title_info_dict[t]['publication_date'])
df_rank['semantic_authors'] = df_rank['title'].map(lambda t: ", ".join(title_info_dict[t]['authors']))
df_rank['semantic_titles'] = df_rank['title'].map(lambda t: title_info_dict[t]['title'])

# Save the updated DataFrame to a CSV file
output_file_path = os.path.join(folder_path, 'publication_date_with_rank_final.csv')
df_rank.to_csv(output_file_path, index=False)
print(f"df_rank has been saved to {output_file_path}")

df_rank[:20]

"""## Post processing"""

# Define the file path for the new file
output_file_path = os.path.join(folder_path, 'publication_date_with_rank_final.csv')

df_rank = pd.read_csv(output_file_path)
print(len(df_rank['submission_id'].unique()))
print(len(df_rank['author_id'].unique()))

import pandas as pd
from datetime import datetime
import numpy as np

# Function to process publication dates
def process_publication_date(date_value):
    try:
        # Check if it's a string representation of a valid date
        if isinstance(date_value, str):
            if date_value == "['Need_Check']":
                return np.nan  # Convert Need_Check to NaN
            else:
                # Parse valid dates
                return datetime.strptime(date_value.strip(), "%Y-%m-%d")
        else:
            return np.nan  # Handle non-string cases
    except Exception as e:
        print(f"Error parsing date: {date_value}, Error: {e}")
        return np.nan  # Handle parsing errors

# Apply the function to the semantic_publication_date column
df_rank['semantic_publication_date'] = df_rank['semantic_publication_date'].apply(process_publication_date)

# Verify the changes
print(df_rank['semantic_publication_date'])

df_rank = df_rank.drop_duplicates(subset=['submission_id', 'author_id'])
print(len(df_rank['submission_id'].unique()))

# Filter out rows where 'semantic_citation' is 'Need_Check'
df_filtered = df_rank[df_rank['semantic_publication_date'].notna()]
print(len(df_filtered['submission_id'].unique()))
print(len(df_filtered['author_id'].unique()))

df_filtered

final_output_path = os.path.join(folder_path, 'publication_date_with_rank_final_2.csv')
# Save the DataFrame to the specified path
df_filtered.to_csv(final_output_path, index=False)