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

#Sbx19990820

len(df_rank['submission_id'].unique())

# Base URLs and headers for the Semantic Scholar API
BASE_URL_SEARCH = "https://api.semanticscholar.org/graph/v1/paper/search"
BASE_URL_CITATIONS = "https://api.semanticscholar.org/graph/v1/paper/{paper_id}/citations"
# API_KEY = "xxx"  # Replace with your actual API key
# HEADERS = {"x-api-key": API_KEY}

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
                    'fields': 'citingPaper.publicationDate,citingPaper.authors',
                    'offset': offset,
                    'limit': limit
                }
            )
            time.sleep(1)  # Respect API rate limit

            if response.status_code == 200:
                data = response.json().get('data', [])
                # print(f"Data for ID '{paper_id}': {data}")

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
        time.sleep(2)  # Respect rate limit
        if response.status_code == 200:
            data = response.json().get('data', [])
            # print(f"Data for title '{title}': {data}")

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

def get_citations_by_date_range_except_self(original_author_list, paper_id):
    """
    Retrieve the number of citations for a paper within a specific date range,
    excluding self-citations.

    Args:
    - title (str): Paper title used to search for paperId and original authors.

    Returns:
    - list: Citation count per date bin, excluding self-citations.
    """

    citation_count = [0] * len(start_date_list)  # safe in case the length changes
    offset = 0
    limit = 100

    try:
        while True:
            response = requests.get(
                BASE_URL_CITATIONS.format(paper_id=paper_id),
                # headers=HEADERS,
                params={
                    'fields': 'citingPaper.publicationDate,citingPaper.authors',
                    'offset': offset,
                    'limit': limit
                }
            )
            time.sleep(1)  # Respect API rate limit

            if response.status_code == 200:
                data = response.json().get('data', [])
                # print(f"Retrieved {len(data)} citations for ID '{paper_id}'")

                for citation in data:
                    publication_date_str = citation.get('citingPaper', {}).get('publicationDate', None)
                    citing_authors_raw = citation.get('citingPaper', {}).get('authors', [])
                    citing_author_list = [author['name'] for author in citing_authors_raw]

                    # print(f"Citing Authors: {citing_author_list}")
                    # print(f"Publication Date: {publication_date_str}")

                    # Intersection check
                    set_citing = set(citing_author_list)
                    set_original = set(original_author_list)
                    intersect = len(set_citing & set_original) == 0
                    intersect = True if intersect else False

                    if publication_date_str and intersect:
                        publication_date = datetime.strptime(publication_date_str, "%Y-%m-%d")
                        for i in range(len(start_date_list)):
                            start_date = datetime.strptime(start_date_list[i], "%Y-%m-%d")
                            end_date = datetime.strptime(end_date_list[i], "%Y-%m-%d")
                            if start_date <= publication_date <= end_date:
                                citation_count[i] += 1

                if len(data) < limit:
                    break
                offset += limit
            else:
                print(f"Error: {response.status_code}, {response.text}")
                return "Need_Check"
    except Exception as e:
        print(f"Error retrieving citations for paper ID '{paper_id}': {e}")
        return "Need_Check"

    # print('*' * 30)
    return citation_count




# Define the function to search Semantic Scholar by title and get citations from 2023-2024
def get_citations_except_self_by_title(title):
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
        time.sleep(2)  # Respect rate limit
        if response.status_code == 200:
            data = response.json().get('data', [])

            # Check if data is empty
            if not data:
                return {'title': "Need_Check", 'authors': ["Need_Check"], 'citation': "Need_Check"}

            paper_info = data[0]
            paper_title = paper_info.get('title', 'N/A')
            original_author_list = [author['name'] for author in paper_info.get('authors', [])]
            paper_id = paper_info.get('paperId', None)
            # print(paper_id)

            if not paper_id:
                return {'title': paper_title, 'authors': original_author_list, 'citation': "Need_Check"}

            # Retrieve citations for the paper ID from 2023-2024
            citation_count_2023_2024 = get_citations_by_date_range_except_self(original_author_list, paper_id)
            return {
                'title': paper_title,
                'authors': original_author_list,
                'citation': citation_count_2023_2024
            }

        else:
            return {'title': "Need_Check", 'authors': ["Need_Check"], 'citation': "Need_Check"}
    except Exception as e:
        print(f"Error for title '{title}': {e}")
        return {'title': "Need_Check", 'authors': ["Need_Check"], 'citation': "Need_Check"}



paper = "What is Essential for Unseen Goal Generalization of Offline Goal-conditioned RL?"
get_citations_except_self_by_title(paper)

"""
Data for ID '417301d5b40c5d2bbc307a9dd3e323416989f80e': [
    {'citingPaper': {'paperId': '06390ca6647857956f550a0784a1914cfea4d4b0', 'publicationDate': '2024-11-15', 'authors': [{'authorId': '2130334228', 'name': 'Meenatchi Sundaram Muthu Selva Annamalai'}, {'authorId': '2324784942', 'name': 'Borja Balle'}, {'authorId': '1728207', 'name': 'Emiliano De Cristofaro'}, {'authorId': '2270174566', 'name': 'Jamie Hayes'}]}},
     {'citingPaper': {'paperId': '45b1019f0c9ba3244df6dfcea8ee9e9fed69580c', 'publicationDate': '2024-10-11', 'authors': [{'authorId': '2263469021', 'name': 'Buxin Su'}, {'authorId': '2263683553', 'name': 'Weijie J. Su'}, {'authorId': '2263944757', 'name': 'Chendi Wang'}]}},
      {'citingPaper': {'paperId': 'b0edfaab2fc71ed00ec32565be5e891015f111f7', 'publicationDate': '2024-09-16', 'authors': [{'authorId': '2324731664', 'name': 'Jessica Smith'}, {'authorId': '2324111933', 'name': 'David Williams'}, {'authorId': '2324149653', 'name': 'Emily Brown'}]}},
       {'citingPaper': {'paperId': '7905de103b48d57be9953f45f2ecf5adb776765b', 'publicationDate': '2024-09-14', 'authors': [{'authorId': '2321447796', 'name': 'Weijie J. Su'}]}},
        {'citingPaper': {'paperId': '0cb541d4a237603e259ced37e1fbb6e786514b71', 'publicationDate': '2024-07-25', 'authors': [{'authorId': '2108176637', 'name': 'Yi-xiao Liu'}, {'authorId': '2294019453', 'name': 'Yuhan Liu'}, {'authorId': '2304750219', 'name': 'Li Xiong'}, {'authorId': '2304905656', 'name': 'Yujie Gu'}, {'authorId': '2271375169', 'name': 'Hong Chen'}]}},
         {'citingPaper': {'paperId': '6f3f7c0249d2bde576f4c0e23a580a0ab5fad88f', 'publicationDate': '2024-07-22', 'authors': [{'authorId': '2124824867', 'name': 'Jungang Yang'}, {'authorId': '2236497813', 'name': 'Zhe Ji'}, {'authorId': '2237807428', 'name': 'Liyao Xiang'}]}},
          {'citingPaper': {'paperId': 'a22b63e2dc52d2f0bd111236b498989887617d36', 'publicationDate': '2024-05-14', 'authors': [{'authorId': '2263944757', 'name': 'Chendi Wang'}, {'authorId': '2144322624', 'name': 'Yuqing Zhu'}, {'authorId': '2282875732', 'name': 'Weijie J. Su'}, {'authorId': '2288364999', 'name': 'Yu-Xiang Wang'}]}},
           {'citingPaper': {'paperId': '1ab4b85af8960084550bc31f68b88f5ca832c5ed', 'publicationDate': '2024-03-24', 'authors': [{'authorId': '2117833553', 'name': 'Wenjie Wang'}, {'authorId': '48475903', 'name': 'Pengfei Tang'}, {'authorId': '2280063994', 'name': 'Jian Lou'}, {'authorId': '2290970303', 'name': 'Yuanming Shao'}, {'authorId': '2287709783', 'name': 'Lance Waller'}, {'authorId': '2290927848', 'name': 'Yi-an Ko'}, {'authorId': '2291001747', 'name': 'Li Xiong'}]}},
            {'citingPaper': {'paperId': '6ba8972d91654cd11fdc919103f46aa462ce100c', 'publicationDate': '2024-03-01', 'authors': [{'authorId': '2289611770', 'name': 'Jinho Bok'}, {'authorId': '2263683553', 'name': 'Weijie J. Su'}, {'authorId': '3407979', 'name': 'Jason M. Altschuler'}]}},
             {'citingPaper': {'paperId': '7d7e82810d60101189b1fbc2c0b2804b07bb667b', 'publicationDate': None, 'authors': [{'authorId': '2110943713', 'name': 'Shi Xu'}, {'authorId': '2268354940', 'name': 'Chendi Wang'}, {'authorId': '46912312', 'name': 'W. Sun'}, {'authorId': '2268330755', 'name': 'Guang Cheng'}]}}
    ]
"""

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
        paper_info = get_citations_except_self_by_title(title)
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
output_file_path = os.path.join(output_path, 'citation_with_rank_except_self_cite.csv')
df_rank.to_csv(output_file_path, index=False)
print(f"df_rank has been updated to {output_file_path}")

df_rank

"""## Post processing"""

# Define the file path for the new file
output_path = os.path.join(dictionary_path, 'Final_Data/')
output_file_path = os.path.join(output_path, 'citation_with_rank_except_self_cite.csv')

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

final_output_path = os.path.join(output_path, 'citation_with_rank_except_self_cite_2.csv')
# Save the DataFrame to the specified path
df_filtered_2.to_csv(final_output_path, index=False)

print("File saved to Google Drive at:", output_path)

df_filtered_2