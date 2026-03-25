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

dictionary_path = '/content/drive/MyDrive/Research/ICML_2023_Ranking_Citation/'

# Define the folder path
folder_path = os.path.join(dictionary_path, 'Raw_Data/')

# Load df_rank from Google Drive
file_path_df_rank = os.path.join(folder_path, 'citation_with_rank_cleaned.csv')

# Define the file path for the new file
output_path = os.path.join(dictionary_path, 'Final_Data/')

df_rank = pd.read_csv(file_path_df_rank)

start_date_list = ['2023-07-23','2023-09-23','2023-11-23','2024-01-23','2024-03-23','2024-05-23','2024-07-23','2024-09-23']
end_date_list = ['2023-09-22','2023-11-22','2024-01-22','2024-03-22','2024-05-22','2024-07-22','2024-09-22','2024-11-22']

# df_rank = df_rank[:50]

# df_rank['title']

len(df_rank['submission_id'].unique())

# Base URLs and headers for the Semantic Scholar API
BASE_URL_SEARCH = "https://api.semanticscholar.org/graph/v1/paper/search"
BASE_URL_CITATIONS = "https://api.semanticscholar.org/graph/v1/paper/{paper_id}/citations"
# API_KEY = "xxx"  # Replace with your actual API key
# HEADERS = {"x-api-key": API_KEY}

# Define the function to search Semantic Scholar by title and get citations from 2023-2024
def get_recent_citations_by_title(title):
    try:
        # Search for the paper to get its ID
        response = requests.get(
            BASE_URL_SEARCH,
            # headers=HEADERS,
            params={
                'query': title,
                'fields': 'title,authors,paperId'
            }
        )
        time.sleep(1)  # Respect rate limit

        if response.status_code == 200:
            data = response.json().get('data', [])

            # Check if data is empty
            if not data:
                return {'title': "Need_Check", 'authors': ["Need_Check"], 'citation': "Need_Check"}

            paper_info = data[0]
            paper_title = paper_info.get('title', 'N/A')
            authors = [author['name'] for author in paper_info.get('authors', [])]
            paper_id = paper_info.get('paperId', None)
            # print(paper_id)

            if not paper_id:
                return {'title': paper_title, 'authors': authors, 'citation': "Need_Check"}

            # Retrieve citations for the paper ID from 2023-2024
            citation_count_2023_2024 = get_citations_by_date_range(paper_id)
            return {
                'title': paper_title,
                'authors': authors,
                'citation': citation_count_2023_2024
            }
        else:
            return {'title': "Need_Check", 'authors': ["Need_Check"], 'citation': "Need_Check"}
    except Exception as e:
        print(f"Error for title '{title}': {e}")
        return {'title': "Need_Check", 'authors': ["Need_Check"], 'citation': "Need_Check"}


def get_citations_by_date_range(paper_id):
    """
    Retrieve the number of citations for a paper within a specific date range.

    Args:
    - paper_id (str): Semantic Scholar paper ID.
    - start_date (str): Start date in "YYYY-MM-DD" format.
    - end_date (str): End date in "YYYY-MM-DD" format.

    Returns:
    - int: Count of citations within the specified date range.
    """
    citation_count = [0, 0, 0, 0, 0, 0, 0, 0]
    offset = 0
    limit = 100

    try:
        while True:
            response = requests.get(
                BASE_URL_CITATIONS.format(paper_id=paper_id),
                # headers=HEADERS,
                params={
                    'fields': 'citingPaper.publicationDate',
                    'offset': offset,
                    'limit': limit
                }
            )
            time.sleep(2)  # Respect API rate limit

            if response.status_code == 200:
                data = response.json().get('data', [])

                # Filter by publication date
                for citation in data:
                    publication_date_str = citation.get('citingPaper', {}).get('publicationDate', None)
                    if publication_date_str:
                        publication_date = datetime.strptime(publication_date_str, "%Y-%m-%d")
                        for i in range(len(start_date_list)):
                          start_date = datetime.strptime(start_date_list[i], "%Y-%m-%d")
                          end_date = datetime.strptime(end_date_list[i], "%Y-%m-%d")
                          if start_date <= publication_date <= end_date:
                            citation_count[i] += 1

                # Exit if no more data
                if len(data) < limit:
                    break
                offset += limit
            else:
                print(f"Error: {response.status_code}, {response.text}")
                return "Need_Check"
    except Exception as e:
        print(f"Error retrieving citations for paper ID '{paper_id}': {e}")
        return "Need_Check"

    return citation_count

# Generate a unique list of titles from df_rank
title_list = df_rank['title'].unique().tolist()
print(f"Total number of submissions: {len(title_list)}")

# Initialize title_info_dict with "Need_Check" for each title
title_info_dict = {title: {'title': "Need_Check", 'authors': ["Need_Check"], 'citation': "Need_Check"} for title in title_list}

# Retry for titles with "Need_Check" up to 5 times with Levenshtein distance checks
for attempt in range(5):
    need_check_titles = [title for title, info in title_info_dict.items() if info['citation'] == "Need_Check"]

    if not need_check_titles:
        print("All titles have been successfully updated.")
        break

    for title in need_check_titles:
        paper_info = get_recent_citations_by_title(title)
        print(paper_info)

        # Get 'author_full_names' and 'title' from df_rank for comparison
        author_full_names = df_rank[df_rank['title'] == title]['author_full_names'].iloc[0]
        original_title = df_rank[df_rank['title'] == title]['title'].iloc[0]

        # Clean and concatenate author names and titles into single strings without any punctuation or spaces
        semantic_authors_str = "".join("".join(paper_info['authors']).replace("'", "").replace(",", "").replace(" ", "").replace("[", "").replace("]", ""))
        author_full_names_str = "".join("".join(author_full_names).replace("'", "").replace(",", "").replace(" ", "").replace("[", "").replace("]", ""))
        # Clean and concatenate titles into single strings
        semantic_title_str = paper_info['title'].replace("'", "").replace(",", "").replace(" ", "").replace("[", "").replace("]", "")
        original_title_str = original_title.replace("'", "").replace(",", "").replace(" ", "").replace("[", "").replace("]", "")

        # print(semantic_authors_str)
        # print(author_full_names_str)
        # print(semantic_title_str)
        # print(original_title_str)

        # Calculate Levenshtein distances
        authors_distance = levenshtein_distance(semantic_authors_str, author_full_names_str)
        title_distance = levenshtein_distance(semantic_title_str, original_title_str)

        # Check if distances are within acceptable range
        if (authors_distance <= 20 and title_distance <= 20) or title_distance == 0:
            title_info_dict[title] = paper_info
        else:
            title_info_dict[title] = {'title': paper_info['title'], 'authors': paper_info['authors'], 'citation': "Need_Check"}

    # Optional delay
    time.sleep(2)

    remaining_need_check = sum(1 for info in title_info_dict.values() if info['citation'] == "Need_Check")
    print(f"After attempt {attempt + 1}, {remaining_need_check} titles remain with 'citation': 'Need_Check'.")

# Final output to DataFrame
df_rank['semantic_citation_list'] = df_rank['title'].map(lambda t: title_info_dict[t]['citation'])
df_rank['semantic_authors'] = df_rank['title'].map(lambda t: ", ".join(title_info_dict[t]['authors']))
df_rank['semantic_titles'] = df_rank['title'].map(lambda t: title_info_dict[t]['title'])

"""## Save the final output"""

# Save the updated DataFrame to a CSV file
output_file_path = os.path.join(output_path, 'citation_with_rank_final_5.csv')
df_rank.to_csv(output_file_path, index=False)
print(f"df_rank has been updated to {output_file_path}")

"""## Post processing"""

# Define the file path for the new file
output_path = os.path.join(dictionary_path, 'Final_Data/')
output_file_path = os.path.join(output_path, 'citation_with_rank_final_5.csv')

df_rank = pd.read_csv(output_file_path)
print(len(df_rank['submission_id'].unique()))
print(len(df_rank['author_id'].unique()))

df_rank = df_rank.drop_duplicates(subset=['submission_id', 'author_id'])
print(len(df_rank['submission_id'].unique()))

# Filter out rows where 'semantic_citation' is 'Need_Check'
df_filtered = df_rank[df_rank['semantic_citation_list'] != 'Need_Check']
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
    citation_list = group['semantic_citation_list'].tolist()
    author_data[author_id] = (rank_list, citation_list)

import ast

# Create a set of author IDs with multiple submissions
authors_with_multiple_ids = set(authors_with_multiple_submissions['author_id'].unique())

# Filter the DataFrame to retain only rows with authors in authors_with_multiple_ids
df_filtered_2 = df_filtered[df_filtered['author_id'].isin(authors_with_multiple_ids)]

# Convert the string representation of lists into actual lists
df_filtered_2['semantic_citation_list'] = df_filtered_2['semantic_citation_list'].apply(ast.literal_eval)
# Sum all the integers in the lists
df_filtered_2['semantic_citation'] = df_filtered_2['semantic_citation_list'].apply(sum)
# Print the resulting column
print(df_filtered_2['semantic_citation'])

# Identify and print authors who were deleted
deleted_authors = set(df_filtered['author_id'].unique()) - authors_with_multiple_ids
print("Deleted authors:", deleted_authors)

final_output_path = os.path.join(output_path, 'citation_with_rank_final_6.csv')
# Save the DataFrame to the specified path
df_filtered_2.to_csv(final_output_path, index=False)

print("File saved to Google Drive at:", output_path)

