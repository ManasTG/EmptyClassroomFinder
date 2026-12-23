import json
import time
from pathlib import Path
from selenium import webdriver
from selenium.webdriver.firefox.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.common.exceptions import TimeoutException, WebDriverException

allData = []    # List of all the data (section, subject, classroom, period, daye)

xStart = 345    # monday starting x-isus
yStart = 420    # monday starting y-axis
periodWidth = 285 # each period block size (x-axis), for lab -> 570
dayHeight = 255 # each day's block size (y-axis)

universityTimetableSite = "https://iilmgn.edupage.org/timetable/"

maxRetries = 3

testEnv = Path("../.testEnv").exists()    # For TESTING

testChooser = 0

if testEnv: # ADD CHECKS FOR TESTING IF WE NEED TO CHECK ONLY ONE BATCH OR ALL
    testChooser = int(input("1->run one classroom, 2->run full classroom"))


def create_driver():

    options = Options()     # Needs changing when deploying to the server

    if testEnv:
        options.binary_location = "/snap/firefox/current/usr/lib/firefox/firefox" # FOR TESTING
    else:
        options.add_argument("--headless")  # FOR PRODUCTION

    return(webdriver.Firefox(options=options))


def load_page():
    for attempt in range(1, maxRetries + 1):
        driver = None

        try:
            print(f"Tries: {attempt}/{maxRetries}")
            driver = create_driver()

            # Loads the browser and the uni site
            driver.get(universityTimetableSite)

            # Wait to see if button loads or not
            WebDriverWait(driver, 20).until(
                lambda d: d.find_element(
                    By.CSS_SELECTOR,
                    'span[title="Classes"]'
                )
            )

            return driver

        except WebDriverException:
            print("Website not loaded")

        if driver:
            driver.quit()

        if attempt < maxRetries:
            print("Retry")
            time.sleep(3)

    raise RuntimeError(f"Website fails to load after {maxRetries} attempts.")


driver = load_page()

try:
    # Faculty list; for checking ambiguity
    faculty = driver.find_element("css selector", 'span[title="Teachers"]').click()
    facultyDropdown = driver.find_element("css selector",'[class ="dropDownPanel asc-context-menu"]')
    facultyNames = facultyDropdown.find_elements("xpath", 'li/a')

    facutlyList = []    # This typo was a pain, so no changing :P
    for facultyName in facultyNames:
        facutlyList.append(facultyName.text)    # adds faculty's name in the "facutlyList" dict

    if testEnv:
        print("Faculty Name Extracted")

    # Interaction with the classes drop-down menu
    classes = driver.find_element("css selector",'span[title="Classes"]').click()

    dropdown = driver.find_element("css selector", '[class ="dropDownPanel asc-context-menu"]')
    sections = dropdown.find_elements("xpath", 'li/a')

    # Loop and Store the name of the sections
    if testEnv and testChooser == 1:
        sectionList = ['1BCA1'] # FOR TESTING
    elif not testEnv or testChooser == 2:
        sectionList = []  # FOR PRODUCTION

        for section in sections:
            sectionList.append(section.text)    # add section/batch names in the "sections" list

        print(sectionList)

    # Parsing
    days = {
        0:"Monday",
        1:"Tuesday",
        2:"Wednesday",
        3:"Thursday",
        4:"Friday",
        5:"Saturday"
    }

    def labChecker():
        labCheck = float(rect.get_attribute("width"))

        if labCheck > periodWidth:
            return[round(period+1), round(period+2)]

        else:
            return[round(period+1)]


    for i in range(len(sectionList)):
        classes = driver.find_element("css selector",'span[title="Classes"]').click()
        dropdown = driver.find_element("css selector", '[class ="dropDownPanel asc-context-menu"]')
        section = dropdown.find_element("xpath", f'//a[text()="{sectionList[i]}"]')

        section.click()

        WebDriverWait(driver, 10).until(
            lambda d: len(
                d.find_elements(
                    By.CSS_SELECTOR,
                    'rect[fill="transparent"]'
                )
            ) > 0
        )

        # print("============================")
        # print(sectionList[i])
        # print("============================")

        rects = driver.find_elements(
        "css selector",
        'rect[fill="transparent"]'
        )

        for rect in rects:  # Finds which period and day it is.

            title = rect.find_elements("tag name", "title")

            x = float(rect.get_attribute("x"))
            y = float(rect.get_attribute("y"))

            period = (x - xStart) / periodWidth
            day = (y - yStart) / dayHeight

            if not title:
                continue

            title = title[0].get_attribute("textContent")
            parts = title.split("\n")   # To split off the content in title (subject [0], faculty [1], classroom [2])

            # classroom = parts[2].strip() if len(parts)==3 else parts[3].strip() # Check if there is lab or not
            if parts[-1].strip() in facutlyList:
                classroom = None
            else:
                classroom =  parts[-1].strip()

            subject = parts[0].strip()

            data = {
                "Section": sectionList[i],
                "Subject": subject,
                "Classroom": classroom,
                "Period": labChecker(),
                "Day": days[round(day)]
                }

            if testEnv:
                print("--------------------")
                print("Period:", labChecker())
                print("Day:", days[round(day)])
                print("Part:")
                print(parts)
                print("Classroom:", classroom)
                print("TITLE:")
                print(title) # [0].get_attribute("textContent"))
                print(data)

            allData.append(data)  # appends each data in the list


    if testEnv:
        with open("testTimetable.json", "w", encoding="utf-8") as f:
            json.dump(allData, f, indent=4, ensure_ascii=False)
    else:
        with open("timetable.json", "w", encoding="utf-8") as f:  # FOR PRODUCTION
            json.dump(allData, f, indent=4, ensure_ascii=False)

finally:
    driver.quit()   # Exit the browser
