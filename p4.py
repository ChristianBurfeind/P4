#P4 General Conference Web Scrapping
#Christian Burfeind, Isaac Fisher, Alan Loyoza, Josh Eastland

# Project Part 1 - Christian: Initial Setup & Main Page Scraping
# Description: This script handles the main menu, resets the database, 
# and scrapes the General Conference index page for specific talk URLs.

import requests
from bs4 import BeautifulSoup
import pandas as pd
from sqlalchemy import create_engine, text
import matplotlib.pyplot as plot
from urllib.parse import quote_plus

# INITIAL SETUP - creating engine and connecting with SQL
sPass = input('\nEnter Personal Postgres Password: ')
# Creating the engine globally so it can be used throughout the script
engine = create_engine(f'postgresql://postgres:{quote_plus(sPass)}@localhost:5432/is303')

# ============================================================
# Project Part 2 - Isaac: Individual Talk Data Extraction
# Description: This function receives the list of talk URLs from
# Christian's scraper and loops through each one. For each talk
# page it extracts the speaker name, talk title, and kicker quote,
# then counts how many times each of the 87 books of scripture
# appears in the footnotes. Each talk's data is saved to Postgres.
# ============================================================

# Template dictionary with all 87 standard works books plus metadata fields.
# We copy this fresh for every talk so counts don't carry over between talks.
STANDARD_WORKS_TEMPLATE = {
    'Speaker_Name': '', 'Talk_Name': '', 'Kicker': '',
    'Matthew': 0, 'Mark': 0, 'Luke': 0, 'John': 0, 'Acts': 0,
    'Romans': 0, '1 Corinthians': 0, '2 Corinthians': 0,
    'Galatians': 0, 'Ephesians': 0, 'Philippians': 0, 'Colossians': 0,
    '1 Thessalonians': 0, '2 Thessalonians': 0, '1 Timothy': 0,
    '2 Timothy': 0, 'Titus': 0, 'Philemon': 0, 'Hebrews': 0,
    'James': 0, '1 Peter': 0, '2 Peter': 0, '1 John': 0,
    '2 John': 0, '3 John': 0, 'Jude': 0, 'Revelation': 0,
    'Genesis': 0, 'Exodus': 0, 'Leviticus': 0, 'Numbers': 0,
    'Deuteronomy': 0, 'Joshua': 0, 'Judges': 0, 'Ruth': 0,
    '1 Samuel': 0, '2 Samuel': 0, '1 Kings': 0, '2 Kings': 0,
    '1 Chronicles': 0, '2 Chronicles': 0, 'Ezra': 0, 'Nehemiah': 0,
    'Esther': 0, 'Job': 0, 'Psalm': 0, 'Proverbs': 0,
    'Ecclesiastes': 0, 'Song of Solomon': 0, 'Isaiah': 0,
    'Jeremiah': 0, 'Lamentations': 0, 'Ezekiel': 0, 'Daniel': 0,
    'Hosea': 0, 'Joel': 0, 'Amos': 0, 'Obadiah': 0, 'Jonah': 0,
    'Micah': 0, 'Nahum': 0, 'Habakkuk': 0, 'Zephaniah': 0,
    'Haggai': 0, 'Zechariah': 0, 'Malachi': 0,
    '1 Nephi': 0, '2 Nephi': 0, 'Jacob': 0, 'Enos': 0,
    'Jarom': 0, 'Omni': 0, 'Words of Mormon': 0, 'Mosiah': 0,
    'Alma': 0, 'Helaman': 0, '3 Nephi': 0, '4 Nephi': 0,
    'Mormon': 0, 'Ether': 0, 'Moroni': 0,
    'Doctrine and Covenants': 0, 'Moses': 0, 'Abraham': 0,
    'Joseph Smith\u2014Matthew': 0, 'Joseph Smith\u2014History': 0,
    'Articles of Faith': 0
}


def scrape_talks(talk_urls):
    """
    Loops through each talk URL, extracts metadata and scripture
    reference counts, and saves each row to the general_conference
    table in Postgres.

    Parameters:
        talk_urls (list): List of full talk URLs from Christian's scraper.
    """

    for url in talk_urls:
        print(f"trying to scrape url: {url}")

        # Load the individual talk page
        response = requests.get(url)
        talk_soup = BeautifulSoup(response.content, 'html.parser')

        # --- METADATA EXTRACTION ---

        # Get the talk title from the <h1> tag
        title_tag = talk_soup.find('h1')
        talk_name = title_tag.get_text(strip=True) if title_tag else 'Unknown'

        # Skip pages that aren't actual talks
        skips = ['Sustaining', 'Introduction']
        if any(word in talk_name for word in skips):
            print(f"  -> Skipping non-talk page: {talk_name}")
            continue

        # Get the speaker name. The site displays it as "By Elder John Smith",
        # so we strip the first 3 characters ("By ") to get just the name.
        speaker_tag = talk_soup.find('p', class_='author-name')
        if speaker_tag:
            speaker_text = speaker_tag.get_text(strip=True)
            # Remove the "By " prefix if present
            speaker_name = speaker_text[3:] if speaker_text.startswith('By ') else speaker_text
        else:
            speaker_name = 'Unknown'

        # Get the kicker — the styled opening quote shown before the talk body
        kicker_tag = talk_soup.find('p', class_='kicker')
        kicker = kicker_tag.get_text(strip=True) if kicker_tag else ''

        # --- FOOTNOTE LOGIC ---

        # Make a fresh copy of the template so this talk starts with all zeros.
        # Using .copy() so the template itself is never modified.
        talk_data = STANDARD_WORKS_TEMPLATE.copy()

        # Store the metadata we just scraped into the dictionary
        talk_data['Speaker_Name'] = speaker_name
        talk_data['Talk_Name'] = talk_name
        talk_data['Kicker'] = kicker

        # Locate the footnotes section — it lives in <footer class="notes">.
        # Some talks have no references at all, so this may return None.
        footnotes_section = talk_soup.find('footer', class_='notes')

        # --- SCRIPTURE COUNTING ---

        if footnotes_section is not None:
            # Get all the text from the footnotes so we can search it
            footnotes_text = footnotes_section.get_text()

            # Loop through each key in the dictionary. For scripture books
            # (not the metadata fields), count how many times that book name
            # appears in the footnote text and store the result.
            for book in talk_data:
                if book in ('Speaker_Name', 'Talk_Name', 'Kicker'):
                    continue  # Skip the non-scripture metadata fields
                talk_data[book] = footnotes_text.count(book)
        else:
            # No footnotes section found — all scripture counts stay at 0,
            # which is already the default from the template copy above.
            print(f"  -> No references found for: {talk_name}")

        # --- SAVE TO DATABASE ---

        # Convert the single-talk dictionary to a one-row DataFrame,
        # then append it to the general_conference table in Postgres.
        talk_df = pd.DataFrame([talk_data])
        talk_df.to_sql('general_conference', engine, if_exists='append', index=False)

    print("\nYou've saved the scraped data to your postgres database.")


def main():
    while True:
        # Requirement: Ask the user to enter 1 or 2
        print("\n")
        print("GENERAL CONFERENCE SCRAPER")
        print("\n")

        user_choice = input("If you want to scrape data, enter 1.\nIf you want to see summaries of stored data, enter 2.\n\nEnter any other value to exit the program: ")

        if user_choice == '1':
            # --- DATABASE RESET ---
            # Requirement: Run sql query to drop the general_conference table if it exists
            conn = engine.connect()
            conn.execute(text("DROP TABLE IF EXISTS general_conference;"))

            # Ensures the drop is processed immediately
            conn.commit() 
            print("\nDatabase cleaned: 'general_conference' table dropped.")

            # --- MAIN PAGE SCRAPING (Christian's code) ---
            base_url = "https://www.churchofjesuschrist.org"
            conference_url = f"{base_url}/study/general-conference/2023/10?lang=eng"
            
            print(f"Accessing conference page: {conference_url}...")
            response = requests.get(conference_url)
            soup = BeautifulSoup(response.content, 'html.parser')

            # --- URL EXTRACTION & FILTERING ---
            links = soup.find_all('a')
            talk_urls = []
            
            for link in links:
                href = link.get('href')
                
                if href and '/study/general-conference/2023/10/' in href:
                    skips = ['session', 'sustaining', 'auditing', 'introduction']

                    if any(word in href for word in skips):
                        continue
                    else:
                        full_url = base_url + href
                        if full_url not in talk_urls:
                            talk_urls.append(full_url)
            
            print(f"Found {len(talk_urls)} valid talk URLs.")

            # --- HAND OFF TO ISAAC'S FUNCTION ---
            # Pass the filtered URL list into the talk scraper
            scrape_talks(talk_urls)

            conn.close()

        elif user_choice == '2':
            # This is Josh's section
            print("\n[Handing off to Josh for Data Summaries...]")
            pass 
            
        else:
            print("\nExiting program. Goodbye!")
            break

main()


def show_summaries():
    # Load the data from the database into a DataFrame
    try:
        df = pd.read_sql("SELECT * FROM general_conference", engine)
    except Exception as e:
        print("\nError: Could not find data. Did you run the scraper (Option 1) first?")
        return

    print("\n--- SUMMARY MENU ---")
    print("1. Global Scripture Summary (All Talks)")
    print("2. Individual Talk Scripture Summary")
    summary_choice = input("Select an option: ")

    if summary_choice == '1':
        # --- GLOBAL SUMMARY ---
        # We only want the scripture columns (skipping Speaker, Talk, Kicker)
        # We sum them up and only show books mentioned more than 2 times
        scripture_counts = df.drop(columns=['Speaker_Name', 'Talk_Name', 'Kicker']).sum()
        filtered_counts = scripture_counts[scripture_counts > 2].sort_values(ascending=False)

        # Create the bar chart
        filtered_counts.plot(kind='bar', color='skyblue', edgecolor='black')
        plt.title("Total Scripture References (> 2 counts)")
        plt.xlabel("Books of Scripture")
        plt.ylabel("Number of Times Cited")
        plt.tight_layout() # Prevents labels from getting cut off
        plt.show()

    elif summary_choice == '2':
        # --- INDIVIDUAL TALK SUMMARY ---
        print("\nSelect a talk to view its references:")
        # Use iterrows to show a numbered list of all talks
        for index, row in df.iterrows():
            print(f"{index}: {row['Speaker_Name']} - {row['Talk_Name']}")
        
        try:
            talk_index = int(input("\nEnter the number of the talk: "))
            selected_row = df.iloc[talk_index]
            
            # Filter the selected row to only show scripture books with at least 1 reference
            metadata_cols = ['Speaker_Name', 'Talk_Name', 'Kicker']
            talk_refs = selected_row.drop(labels=metadata_cols)
            filtered_talk_refs = talk_refs[talk_refs > 0]

            # Create the specific chart
            filtered_talk_refs.plot(kind='bar', color='lightgreen', edgecolor='black')
            plt.title(f"Scripture References for:\n{selected_row['Talk_Name']}")
            plt.ylabel("Reference Count")
            plt.tight_layout()
            plt.show()
        except (ValueError, IndexError):
            print("Invalid selection. Please enter a valid number from the list.")