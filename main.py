import tkinter as tk
from tkinter import ttk, messagebox
import matplotlib.pyplot as plt
import pandas as pd
import os
import sys
import webbrowser
# Set up matplotlib to use a dark background
plt.style.use("dark_background")   # sets axes, text, grid, etc. to light-on-dark

DARK_BG = "#1e1e1e"
DARK_FG = "#f0f0f0"
HEADER_BG = "#2c2c2c"
BUTTON_STYLE = "Accent.TButton"
MAX_COMPOUNDS = 4
MAX_ELEMENTS = 5
MIN_COMPOUNDS = 2

# Translation table to turn normal digits into Unicode subscripts for chemical formulae
SUB = str.maketrans("0123456789", "₀₁₂₃₄₅₆₇₈₉")
VERSION = "v1.3"

def resource_path(relative_path):
    """Return absolute path to resource for PyInstaller or normal execution."""
    try:
        base_path = sys._MEIPASS  # type: ignore
    except AttributeError:
        base_path = os.path.abspath(".")
    return os.path.join(base_path, relative_path)

# Import Periodic Table data from Goodman Sciences GitHub Gist 
# https://gist.github.com/GoodmanSciences/c2dd862cd38f21b0ad36b8f96b4bf1ee
# This CSV contains element names, symbols, atomic numbers, and atomic masses, etc.

df = pd.read_csv(resource_path("Periodic.csv"))
# Add Not Defined option so we can validate the input later
element_options = ["Not Defined"] + sorted(df["Element"].unique())

# UI

class CompoundFrame(ttk.Frame):
    """A frame representing a single constituent of the mixture."""

    def __init__(self, parent, index: int, fraction_type_var: tk.StringVar, on_change):
        super().__init__(parent)
        self.index = index
        self.fraction_type_var = fraction_type_var  # shared StringVar from parent
        self.on_change = on_change  # callback whenever user edits something

        # Dynamic state
        self.element_count = tk.IntVar(value=1)
        self.element_vars: list[tk.StringVar] = []
        self.atom_entries: list[tk.Spinbox] = []
        self.frac_var = tk.StringVar()
        self.frac_var.trace_add("write", lambda *_: self.on_change())
        self.compound_name_var = tk.StringVar()

        self.build_ui()

    def build_ui(self):
        # Row 0: header with constituent number and live‑updating compound formula
        ttk.Label(
            self,
            text=f"Constituent {self.index + 1}",
            font=("Segoe UI", 10, "bold"),
        ).grid(row=0, column=0, sticky="w")

        self.compound_label = ttk.Label(
            self, text="", font=("Segoe UI", 10), foreground="#aaaaaa"
        )
        self.compound_label.grid(row=0, column=1, sticky="w", columnspan=10)

        # Frame holding all element‑specific widgets laid out like a table
        self.elements_frame = ttk.Frame(self)
        self.elements_frame.grid(row=1, column=0, columnspan=10, sticky="w")

        # Controls underneath the element table
        ttk.Label(self, text="Number of Elements:").grid(row=2, column=0, sticky="w")
        tk.Spinbox(
            self,
            from_=1,
            to=MAX_ELEMENTS,
            textvariable=self.element_count,
            width=5,
            command=self.refresh_elements,
        ).grid(row=2, column=1)

        self.frac_label = ttk.Label(self, text="Mass Fraction:")
        self.frac_label.grid(row=3, column=0, sticky="w")
        ttk.Entry(self, textvariable=self.frac_var).grid(row=3, column=1)

        # Validation / error feedback
        self.error_label = ttk.Label(self, text="", foreground="red", justify="left")
        self.error_label.grid(row=4, column=0, columnspan=10, sticky="w")

        self.refresh_elements()  # populate first element widgets
        self.on_change()  # trigger initial validation

    # Element table management

    def refresh_elements(self):
        """Rebuild the mini‑table whenever element_count changes."""
        # Clear existing widgets
        for widget in self.elements_frame.winfo_children():
            widget.destroy()
        self.element_vars.clear()
        self.atom_entries.clear()

        # Column weights – allow element columns to stretch
        self.elements_frame.columnconfigure(0, weight=0)
        for col in range(1, self.element_count.get() + 1):
            self.elements_frame.columnconfigure(col, weight=1)

        # --- Header row (row 0) ------------------------------------------------
        ttk.Label(self.elements_frame, text="", width=18).grid(
            row=0, column=0, pady=2
        )
        for i in range(self.element_count.get()):
            header = ttk.Label(
                self.elements_frame,
                text=f"Element {i + 1}",
                font=("Segoe UI", 10, "bold"),
                anchor="center",
            )
            header.grid(row=0, column=i + 1, padx=5, pady=2, sticky="nsew")

        # --- Element selection row (row 1) ------------------------------------
        ttk.Label(self.elements_frame, text="Element:").grid(
            row=1, column=0, sticky="w", padx=5, pady=2
        )
        # --- Atom count row (row 2) ------------------------------------------
        ttk.Label(self.elements_frame, text="Number of Atoms:").grid(
            row=2, column=0, sticky="w", padx=5, pady=2
        )

        for i in range(self.element_count.get()):
            # Element drop‑down
            elem_var = tk.StringVar(value="Not Defined")
            self.element_vars.append(elem_var)
            option = ttk.OptionMenu(
                self.elements_frame,
                elem_var,
                "Not Defined",
                *element_options,
                command=lambda _=None, idx=i: self.update_atoms(idx),
            )
            option.grid(row=1, column=i + 1, sticky="ew", padx=5, pady=2)

            # Number of atoms spinbox
            atom_var = tk.StringVar(value="1")
            entry = tk.Spinbox(
                self.elements_frame,
                from_=1,
                to=20,
                textvariable=atom_var,
                width=5,
                command=self.update_compound_name,  # catches arrow clicks
            )
            entry.grid(row=2, column=i + 1, sticky="ew", padx=5, pady=2)
            entry.bind("<KeyRelease>", lambda _event: self.update_compound_name())
            self.atom_entries.append(entry)

        self.update_compound_name()

    def update_atoms(self, _index: int):
        """Called when an element dropdown is changed."""
        self.update_compound_name()

    # ----------------------- Validation & naming -----------------------------

    def update_compound_name(self):
        """Build the chemical formula with proper subscripts and show it on the screen."""
        parts: list[str] = []
        for var, entry in zip(self.element_vars, self.atom_entries):
            name = var.get()
            if name == "Not Defined":
                continue
            # Resolve symbol from dataframe
            symbol_series = df[df["Element"] == name]["Symbol"]
            if symbol_series.empty:
                continue
            symbol = symbol_series.values[0]
            try:
                num = int(float(entry.get()))
            except ValueError:
                num = 1
            parts.append(symbol + (str(num).translate(SUB) if num > 1 else ""))

        compound_name = "".join(parts)
        self.compound_name_var.set(compound_name)
        self.compound_label.config(text="→ " + compound_name)
        self.on_change()

    # Helpers

    def is_valid(self) -> bool:
        """Return True if all inputs in this frame are valid."""
        errors: list[str] = []
        # Fraction value
        try:
            val = float(self.frac_var.get())
            if not 0 <= val <= 1:
                errors.append(
                    f"{self.fraction_type_var.get()} fraction must be between 0 and 1."
                )
        except ValueError:
            errors.append(f"{self.fraction_type_var.get()} fraction is missing or invalid.")

        # Elements
        for i, (var, entry) in enumerate(zip(self.element_vars, self.atom_entries)):
            if var.get() == "Not Defined":
                errors.append(f"Element {i + 1} is not defined.")
            if not entry.get().strip():
                errors.append(f"Number of atoms for element {i + 1} is missing.")

        self.error_label.config(text="\n".join(errors))
        return not errors

    def get_data(self):
        """Return a list of tuples (row_from_df, atom_count) and the fraction value."""
        elements: list[tuple[pd.Series, float]] = []
        for var, entry in zip(self.element_vars, self.atom_entries):
            if var.get() == "Not Defined" or not entry.get():
                continue
            row = df[df["Element"] == var.get()]
            if row.empty:
                continue
            try:
                count = float(entry.get())
            except ValueError:
                continue
            elements.append((row.iloc[0], count))

        try:
            frac = float(self.frac_var.get())
        except ValueError:
            frac = -1.0
        return elements, frac


class MassMoleConverter:
    """Main dialog that converts a mixture between mass & mole fractions."""

    def __init__(self, root: tk.Tk):
        self.top = tk.Toplevel(root)
        self.top.title("Mixture Mass/Mole Fraction Converter")
        self.top.configure(bg=DARK_BG)

        # Shared state among constituent frames
        self.compound_frames: list[CompoundFrame] = []
        self.compound_count = tk.IntVar(value=MIN_COMPOUNDS)
        self.basis_var = tk.StringVar()
        self.fraction_mode = tk.StringVar(value="Mass")  # "Mass" or "Mole"
        # React to basis edits
        self.basis_var.trace_add("write", lambda *_: self.validate_fractions())

        # ---------------- Header --------------------------------------------
        ttk.Label(
            self.top,
            text="Mixture Mass/Mole Fraction Converter",
            background=HEADER_BG,
            foreground=DARK_FG,
            font=("Segoe UI", 12, "bold"),
            padding=10,
        ).pack(fill="x")

        # ---------------- Info / warnings -----------------------------------
        limitations = (
            "Limitations:\n"
            "- Only 2 to 4 constituents supported.\n"
            "- Each constituent may contain up to 5 elements.\n"
            "- Fractions must total exactly 1.0."
        )
        ttk.Label(
            self.top,
            text=limitations,
            background=DARK_BG,
            foreground="#ffff66",
            justify="left",
            font=("Segoe UI", 9),
        ).pack(anchor="w", padx=10, pady=(0, 10))

        self.warning_label = ttk.Label(
            self.top,
            text="All fractions must sum to 1.0 and be positive numbers.",
            background=DARK_BG,
            foreground="#ff6666",
            justify="left",
        )
        self.warning_label.pack(anchor="w", padx=10)

        # ---------------- Controls ------------------------------------------
        control_frame = ttk.Frame(self.top)
        control_frame.pack(padx=10, pady=10, anchor="w")

        # number of constituents
        ttk.Label(control_frame, text="Number of Constituents:").grid(row=0, column=0, sticky="w")
        tk.Spinbox(
            control_frame,
            from_=MIN_COMPOUNDS,
            to=MAX_COMPOUNDS,
            textvariable=self.compound_count,
            width=5,
            command=self.refresh_compounds,
        ).grid(row=0, column=1, sticky="w")

        # fraction type (mass or mole)
        ttk.Label(control_frame, text="Fraction Type:").grid(row=1, column=0, sticky="w")
        ttk.OptionMenu(
            control_frame,
            self.fraction_mode,
            self.fraction_mode.get(),
            "Mass",
            "Mole",
            command=lambda _=None: self.update_fraction_labels(),
        ).grid(row=1, column=1, sticky="w")

        # dynamic basis label / entry
        self.basis_label = ttk.Label(control_frame, text="Mass Basis (grams):")
        self.basis_label.grid(row=2, column=0, sticky="w")
        ttk.Entry(control_frame, textvariable=self.basis_var).grid(row=2, column=1, sticky="w")

        # container for constituent frames
        self.compound_container = ttk.Frame(self.top)
        self.compound_container.pack(padx=10, pady=10, fill="both")

        # convert button
        self.convert_btn = ttk.Button(
            self.top, text="Convert", style=BUTTON_STYLE, command=self.convert
        )
        self.convert_btn.pack(pady=10)

        self.refresh_compounds()

    # Constituent frame management

    def refresh_compounds(self):
        # destroy old frames
        for frame in self.compound_frames:
            frame.destroy()
        self.compound_frames.clear()

        # rebuild requested number of frames
        for i in range(self.compound_count.get()):
            frame = CompoundFrame(
                self.compound_container, i, self.fraction_mode, self.validate_fractions
            )
            frame.pack(fill="x", pady=5)
            self.compound_frames.append(frame)

        self.validate_fractions()

    # Dynamic label updates

    def update_fraction_labels(self):
        label_text = (
            "Mass Fraction:" if self.fraction_mode.get() == "Mass" else "Mole Fraction:"
        )
        for frame in self.compound_frames:
            frame.frac_label.config(text=label_text)

        basis_text = (
            "Mass Basis (grams):" if self.fraction_mode.get() == "Mass" else "Mole Basis (mol):"
        )
        self.basis_label.config(text=basis_text)
        self.validate_fractions()

    # Validation

    def validate_fractions(self):
        total = 0.0
        all_valid = True
        errors: list[str] = []

        for frame in self.compound_frames:
            if not frame.is_valid():
                all_valid = False
            total += frame.get_data()[1]

        # Fractions sum check
        if abs(total - 1.0) > 1e-6:
            errors.append("All fractions must sum to 1.0 and be positive numbers.")
            all_valid = False

        # Basis check
        try:
            basis_val = float(self.basis_var.get())
            if basis_val <= 0:
                raise ValueError
        except ValueError:
            errors.append("Basis is not specified.")
            all_valid = False

        # Update warning label
        if errors:
            self.warning_label.config(text="\n".join(errors), foreground="#ff6666")
        else:
            self.warning_label.config(
                text='All validations passed! Please click "Convert".',
                foreground="#66ff66",
            )

        # Enable or disable convert button
        if all_valid:
            self.convert_btn.state(["!disabled"])
        else:
            self.convert_btn.state(["disabled"])

    # Conversion logic

    def convert(self):
        try:
            basis_val = float(self.basis_var.get())
            if basis_val <= 0:
                raise ValueError
        except ValueError:
            messagebox.showerror(
                "Error", "Please enter a valid positive numeric basis value."
            )
            return

        compounds: list[dict[str, float | str]] = []
        for frame in self.compound_frames:
            elements, fraction = frame.get_data()
            if not elements or fraction < 0:
                continue
            molar_mass = sum(data["AtomicMass"] * count for data, count in elements)
            formula = "".join(
                [
                    data["Symbol"] + (str(int(count)) if count > 1 else "")
                    for data, count in elements
                ]
            )
            compounds.append({"name": formula, "mass": molar_mass, "fraction": fraction})

        if not compounds:
            messagebox.showerror("Error", "No valid constituents to convert.")
            return

        labels = [c["name"] for c in compounds]

        if self.fraction_mode.get() == "Mass":
            # mass → mole fractions
            moles = [c["fraction"] * basis_val / c["mass"] for c in compounds]
            total_moles = sum(moles)
            final_vals = [m / total_moles * 100 for m in moles]
            converted_type = "Mole"
        else:
            # mole → mass fractions
            masses = [c["fraction"] * basis_val * c["mass"] for c in compounds]
            total_mass = sum(masses)
            final_vals = [m / total_mass * 100 for m in masses]
            converted_type = "Mass"

        # Pie chart of converted fractions made with matplotlib
        plt.figure(figsize=(6, 6))
        cmap = plt.get_cmap("Dark2")
        colors = [cmap(i) for i in range(len(final_vals))]
        plt.pie(final_vals,labels=labels,autopct="%.2f%%",textprops={"color": DARK_FG},wedgeprops={"edgecolor": "white"},colors=colors)
        plt.title(f"Converted {converted_type} Fractions")
        plt.show()

# Main application class

class MainApp:
    def __init__(self, root: tk.Tk):
        self.root = root
        root.title(f"Chemical Engineering Toolkit {VERSION}")
        root.configure(bg=DARK_BG)

        style = ttk.Style()
        style.theme_use("default")
        style.configure("TFrame", background=DARK_BG)
        style.configure("TLabel", background=DARK_BG, foreground=DARK_FG)
        style.configure("TEntry", fieldbackground="#ffffff", foreground="#000000")
        style.configure(BUTTON_STYLE, background="#444444", foreground=DARK_FG, padding=6)

        # Header
        ttk.Label(
            root,
            text=f"Welcome to the Chemical Engineering Toolkit {VERSION}",
            font=("Segoe UI", 14, "bold"),
            background=HEADER_BG,
            foreground=DARK_FG,
            padding=10,
        ).pack(fill="x")

        # Tools section
        ttk.Label(root, text="🧰 Tools", font=("Segoe UI", 11, "bold"), padding=10).pack(anchor="w")

        ttk.Button(
            root,
            text="🔬 View Periodic Table Info",
            style=BUTTON_STYLE,
            command=self.open_element_info,
        ).pack(pady=(0, 10))

        ttk.Button(
            root,
            text="🧪 Mixture Mass/Mole Fraction Converter",
            style=BUTTON_STYLE,
            command=self.open_converter,
        ).pack(pady=(0, 10))

        # About section
        ttk.Label(root, text="📎 About", font=("Segoe UI", 11, "bold"), padding=(10, 5)).pack(anchor="w")

        ttk.Button(
            root,
            text="🧑‍💻 Developer GitHub",
            style=BUTTON_STYLE,
            command=lambda: self.open_url("https://github.com/angaaruriakhil"),
        ).pack(pady=(0, 10))

        ttk.Button(
            root,
            text="📄 Data Source (Periodic Table)",
            style=BUTTON_STYLE,
            command=lambda: self.open_url(
                "https://gist.github.com/GoodmanSciences/c2dd862cd38f21b0ad36b8f96b4bf1ee"
            ),
        ).pack(pady=(0, 10))

    # Event handlers

    def open_converter(self):
        MassMoleConverter(self.root)

    def open_url(self, url: str):
        webbrowser.open_new_tab(url)

    def open_element_info(self):
        win = tk.Toplevel(self.root)
        win.title("Periodic Table - Element Info")
        win.configure(bg=DARK_BG)

        ttk.Label(
            win,
            text="Select an element:",
            background=DARK_BG,
            foreground=DARK_FG,
        ).pack(padx=10, pady=(10, 0), anchor="w")

        selected_element = tk.StringVar(value=df["Element"].iloc[0])

        def update_info(*_):
            element = selected_element.get()
            data = df[df["Element"] == element].iloc[0]
            text = "\n".join([f"{col}: {data[col]}" for col in df.columns])
            info_label.config(text=text)

        element_menu = ttk.OptionMenu(
            win, selected_element, selected_element.get(), *df["Element"].tolist(), command=update_info
        )
        element_menu.pack(padx=10, pady=5, anchor="w")

        info_label = ttk.Label(
            win,
            text="",
            justify="left",
            background=DARK_BG,
            foreground=DARK_FG,
            font=("Segoe UI", 10),
        )
        info_label.pack(padx=10, pady=(0, 10), anchor="w")
        update_info()


# App start

if __name__ == "__main__":
    root = tk.Tk()
    app = MainApp(root)
    root.mainloop()