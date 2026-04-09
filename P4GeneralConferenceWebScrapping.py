#P4 General Conference Web Scrapping
#Christian Burfeind, 

# Project Part 1 - Christian: Initial Setup & Main Page Scraping
# Description: This script handles the main menu, resets the database, 
# and scrapes the General Conference index page for specific talk URLs.

import requests
from bs4 import BeautifulSoup
import pandas as pd
from sqlalchemy import create_engine, text
import matplotlib.pyplot as plot

# INITIAL SETUP - creating engine and connecting with SQL
# Creating the engine globally so it can be used throughout the script
engine = create_engine('postgresql://postgres:*****@localhost:5432/is303')

def main():
    while True:
        # Requirement: Ask the user to enter 1 or 2
        print("\n")
        print("GENERAL CONFERENCE SCRAPER")
        print("\n")

        user_choice = input("If you want to scrape data, enter 1.\nIf you want to see summaries of stored data, enter 2.\nEnter any other value to exit the program: ")

        if user_choice == '1':
            # --- DATABASE RESET ---
            # Requirement: Run sql query to drop the general_conference table if it exists
            conn = engine.connect()
            conn.execute(text("DROP TABLE IF EXISTS general_conference;"))

            # Ensures the drop is processed immediately
            conn.commit() 
            print("\nDatabase cleaned: 'general_conference' table dropped.")

            # --- MAIN PAGE SCRAPING ---
            # Requirement: Start off on the general conference page
            base_url = "https://www.churchofjesuschrist.org"
            conference_url = f"{base_url}/study/general-conference/2025/10?lang=eng"
            
            print(f"Accessing conference page: {conference_url}...")
            response = requests.get(conference_url)
            soup = BeautifulSoup(response.content, 'html.parser')

            # --- URL EXTRACTION & FILTERING ---
            # Requirement: Load all pages for talks, but leave out video/admin pages
            # We look for all anchor tags that point to the conference path
            links = soup.find_all('a')
            
            talk_urls = []
            
            for link in links:
                href = link.get('href')
                
                # We only want links that lead to actual study content for this specific conference
                if href and '/study/general-conference/2025/10/' in href:
                    
                    # Logic: Avoid pages that contain these keywords as they aren't individual talks
                    # These typically represent session videos or administrative business
                    skips = ['session', 'sustaining-of-church-officers', 'church-auditing-department-report']
                    
                    if any(word in href for word in skips):
                        continue # Skip to the next link
                    else:
                        # Construct the full URL if it's not already in our list
                        full_url = base_url + href
                        if full_url not in talk_urls:
                            talk_urls.append(full_url)
            
            print(f"Found {len(talk_urls)} valid talk URLs.")
            
            # --- HAND OFF ---
            # This is where Isaac's code will take over. 
            # He will loop through the 'talk_urls' list to scrape the details.
            # For now, we will just print the first 3 as a test.
            print("First 3 URLs found:")
            for url in talk_urls[:3]:
                print(f" - {url}")
                
            conn.close() # Close the connection after your task is done

        elif user_choice == '2':
            # This is Josh's section
            print("\n[Handing off to Josh for Data Summaries...]")
            # Josh's function call would go here
            pass 
            
        else:
            print("Exiting program. Goodbye!")
            break

main()