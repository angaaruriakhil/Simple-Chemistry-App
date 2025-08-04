![CEToolkitOverview](./readme_head.png)

# Chemical Engineering Toolkit

A small chemistry-focused Windows application made using:

- [Python](https://www.python.org/)
- [Tkinter](https://docs.python.org/3/library/tkinter.html)
- [pandas](https://pandas.pydata.org/)
- [matplotlib](https://matplotlib.org/)
- [PyInstaller](https://pyinstaller.org/en/stable/)
- [Periodic Table of Elements - Goodman Sciences](https://gist.github.com/GoodmanSciences/c2dd862cd38f21b0ad36b8f96b4bf1ee)

## What features does the application have? 

| Feature | Description |
| ------- | ----------- |
| Element Properties Viewer | Select one of the chemical elements from a dropdown menu to view various properties, including atomic mass, atomic number, chemical symbol and more. The underlying data is indexed using [pandas](https://pandas.pydata.org/) |
| Mixture Mass/Mole Fraction Converter | Seamlessly convert between mass and mole fraction composition for a mixture. Define your mixture freely from 2-4 constituents in a mixture and 1-5 elements per constituent. The underlying data required in the calculations, such as element atomic masses, are indexed using [pandas](https://pandas.pydata.org/). The application then outputs a pie chart with the desired compositions. Data visualisation is done via [matplotlib](https://matplotlib.org/).

## How do I download and use the application?

To use the application, please download the latest version from the **Releases** page, and run the CE_toolkit_{version}.exe file.

## Field Validation for Mixture Mass/Mole Converter

Please note that the Mixture Mass/Mole Converter tool has field validation. This feature is designed to protect the application against invalid inputs from the user, and thus protect the user from any invalid outputs from the program. 

The **Convert** box will be **disabled** until the following conditions are satisfied:

- Sum of fractions for all constituents must total to 1. 
- All elements must be defined via the dropdown selector.
- Number of atoms must be defined for all elements and be > 0. 
- Basis value (mass or mole) must be defined and be > 0. 

The program will give you useful errors in red when the conditions are not satisfied. These will guide you to the solution, so you can get up and running. Once the conditions are fulfilled, you will see a message in green saying *All validations passed! Please click **Convert***

Below is an example of the Field Validation in-play.

![FieldValidation](FieldValidation.png)

## How to build the application from main.py

To build the application make sure you have [Python](https://www.python.org/) and [PyInstaller](https://pyinstaller.org/en/stable/) installed. 

Put main.py in the same directory as the script and run the following command using [cmd](https://learn.microsoft.com/en-us/windows-server/administration/windows-commands/cmd). 

```
python -m PyInstaller --onefile --add-data "Periodic.csv;." main.py --windowed
```

Note the command is going to vary depending on where Python is installed on your PATH etc on your machine. 

## Changelog 

### v1.3 - August 2025

- Massive overhaul of codebase and application as a whole to improve user experience and increase efficiency of code. 
- Note: for transparency. This refactor was done with the assistance of ChatGPT to ease tedium and speed up the workflow. However, all code was vetted, tested and iterated on. 
- Remove repetitious code in favour of leveraging OOP principles by using classes and loops much more effectively.
- Introduce validation of various fields and conditions before **Convert** option is made available to click; this includes: making sure the fractions sum to 1, and the elements, basis and number of atoms are defined.
- Validation ensures no faulty inputs are given by the user before calculation is attempted. The validation also outputs useful errors to the screen guiding the user on what they must remediate. 
- Introduction of validation coincides with the removal of the "lock in compound" box. This is much better as the functionality is now dynamic depending on user input. 
- Introduce support for maximum 5 elements per constituent. 
- Rename "compound" to "constituent" as this is more scientifically accurate in the case of a constituent consisting of a single element e.g. O<sub>2</sub>
- Introduce dark theme which is more aesthetically pleasing, professional and easier on the eye. 
- Overhaul of main menu, now grouped into "Tools" and "About" sections. 
- Element Properties Viewer now opens into it's own window instead of on the main window.
- Changed build flow to utilise PyInstaller instead.

### v1.2 - April 2021

- Removed some unnecessary variables by grouping them into lists and accessing via indexing, reducing complexity. 
- Fixed a nasty bug where the properties of compound 2 were getting mixed up with compound 3 (This bug was likely introduced in v1.1)
- Changed illogical variable names (e.g. clicked11) to more logical ones (e.g. element11) 
- Grouped some functions at the top of the code as opposed to the middle. (All functions should be grouped together in future).
- Reduced line lengths to make code more legible. 
- Fixed a nasty bug that stopped compound 4 from being properly processed, due to incompatibility of float and integer data types being multiplied together. 
- Changed variable names that were very misleading in the mass/mole calculation/conversion functions. Now it is much more clear what is being calculated. 

### v1.1 - April 2021

- You can now specify a mole or mass basis numerically in units of mol or grams respectively.
- Smaller program size.

### v1.0 - February 2021

- Initial release.