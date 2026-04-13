# Josh Eastland
# P4 gorup project (web scraping)

"""Project Part 4: Data Visualization & Summaries (Assigned to: Josh)
Josh will handle the user's second option, retrieving stored data and presenting it visually through charts.
•
Global Summary Chart: Implement "Option 1" of the summary menu, which pulls all data from the database, sums the 
scripture references, and displays a bar chart for books with more than 2 references .

•
Talk Selection Menu: Implement "Option 2," which displays a numbered list of all speakers and talk titles retrieved from the 
database using .iterrows() .

•
Specific Talk Chart: Create a bar chart for a single user-selected talk that shows references for books with at least 1 count, 
including dynamic titles and proper axis labeling ."""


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