"""Interactive Tkinter timetable generator and repair demonstration.

Start from the project folder with: py -3 -m smartschedule.gui
"""

from pathlib import Path
import tkinter as tk
from tkinter import messagebox, ttk

from .data_loader import load_catalog
from .models import DAYS, Preferences
from .preference_search import solve_preferred_schedule
from .repair import count_changed_sections, repair_timetable
from .validation import validate_schedule
from .weekly_view import build_timetable_blocks, create_time_block, format_time

CATALOG_PATH = Path(__file__).resolve().parents[1] / "data" / "courses.json"
COLORS = (
    "#DBEAFE", "#DCFCE7", "#FCE7F3", "#FEF3C7",
    "#EDE9FE", "#CCFBF1", "#FFEDD5", "#E2E8F0",
)


class SmartScheduleGUI:
    """Small desktop interface for exact generation and disruption repair."""

    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.catalog = load_catalog(CATALOG_PATH)
        self.course_ids = list(self.catalog)
        self.requested: list[str] = []
        self.original: dict[str, str] | None = None
        self.views: dict[str, dict[str, str]] = {}
        self.repair_result = None
        self.regeneration_result = None

        root.title("SmartSchedule AI — Timetable Generation and Repair")
        root.geometry("1320x820")
        root.minsize(1050, 680)
        root.columnconfigure(1, weight=1)
        root.rowconfigure(0, weight=1)

        self._create_controls()
        self._create_timetable()
        self._draw_timetable({})

    def _create_controls(self) -> None:
        panel = ttk.Frame(self.root, padding=12)
        panel.grid(row=0, column=0, sticky="ns")

        ttk.Label(panel, text="SmartSchedule AI", font=("Segoe UI", 17, "bold")).pack(
            anchor="w", pady=(0, 3)
        )
        ttk.Label(panel, text="COMP 3106  |  Fictional course dataset").pack(
            anchor="w", pady=(0, 12)
        )

        courses_frame = ttk.LabelFrame(panel, text="1. Select courses (up to 8)", padding=9)
        courses_frame.pack(fill="x", pady=(0, 9))
        list_frame = ttk.Frame(courses_frame)
        list_frame.pack(fill="x")
        self.course_list = tk.Listbox(
            list_frame, selectmode=tk.MULTIPLE, exportselection=False,
            width=39, height=9, font=("Consolas", 10),
        )
        self.course_list.pack(side="left", fill="x")
        scrollbar = ttk.Scrollbar(list_frame, orient="vertical", command=self.course_list.yview)
        scrollbar.pack(side="right", fill="y")
        self.course_list.configure(yscrollcommand=scrollbar.set)
        for course_id in self.course_ids:
            self.course_list.insert(tk.END, f"{course_id}  {self.catalog[course_id].title}")
        for index in range(min(4, len(self.course_ids))):
            self.course_list.selection_set(index)
        ttk.Label(courses_frame, text="Click entries to toggle selection.").pack(
            anchor="w", pady=(5, 0)
        )

        preferences_frame = ttk.LabelFrame(panel, text="2. Student preferences", padding=9)
        preferences_frame.pack(fill="x", pady=(0, 9))
        row = ttk.Frame(preferences_frame)
        row.pack(fill="x", pady=(0, 5))
        ttk.Label(row, text="Avoid before:", width=17).pack(side="left")
        self.early_var = tk.StringVar(value="10:00")
        ttk.Combobox(
            row, textvariable=self.early_var,
            values=("08:00", "09:00", "10:00", "11:00", "12:00"),
            state="readonly", width=9,
        ).pack(side="left")

        row = ttk.Frame(preferences_frame)
        row.pack(fill="x", pady=(0, 5))
        ttk.Label(row, text="Maximum gap (min):", width=17).pack(side="left")
        self.gap_var = tk.StringVar(value="60")
        ttk.Combobox(
            row, textvariable=self.gap_var,
            values=("0", "30", "60", "90", "120", "180"),
            state="readonly", width=9,
        ).pack(side="left")

        ttk.Label(preferences_frame, text="Preferred days off:").pack(anchor="w")
        days_row = ttk.Frame(preferences_frame)
        days_row.pack(anchor="w")
        self.day_vars = {day: tk.BooleanVar(value=day == "Fri") for day in DAYS}
        for day in DAYS:
            ttk.Checkbutton(
                days_row, text=day, variable=self.day_vars[day]
            ).pack(side="left", padx=(0, 5))

        ttk.Button(
            panel, text="Generate preference-optimized timetable",
            command=self._generate,
        ).pack(fill="x", pady=(0, 11))

        disruption_frame = ttk.LabelFrame(panel, text="3. Introduce a disruption", padding=9)
        disruption_frame.pack(fill="x", pady=(0, 9))
        self.mode_var = tk.StringVar(value="section")
        ttk.Radiobutton(
            disruption_frame, text="Make a section unavailable",
            variable=self.mode_var, value="section", command=self._toggle_disruption,
        ).pack(anchor="w")
        ttk.Radiobutton(
            disruption_frame, text="Block a meeting time",
            variable=self.mode_var, value="time", command=self._toggle_disruption,
        ).pack(anchor="w")

        self.section_frame = ttk.Frame(disruption_frame)
        self.section_frame.pack(fill="x", pady=(7, 0))
        self.option_var = tk.StringVar()
        self.option_combo = ttk.Combobox(
            self.section_frame, textvariable=self.option_var,
            values=(), state="readonly", width=30,
        )
        self.option_combo.pack(fill="x")

        self.time_frame = ttk.Frame(disruption_frame)
        self.block_day_var = tk.StringVar(value="Mon")
        self.start_var = tk.StringVar(value="10:00")
        self.end_var = tk.StringVar(value="11:00")
        row = ttk.Frame(self.time_frame)
        row.pack(fill="x")
        ttk.Combobox(
            row, textvariable=self.block_day_var,
            values=DAYS, state="readonly", width=6,
        ).pack(side="left", padx=(0, 4))
        times = tuple(f"{hour:02d}:{minute:02d}"
                      for hour in range(8, 21) for minute in (0, 30))
        ttk.Combobox(
            row, textvariable=self.start_var,
            values=times, state="readonly", width=7,
        ).pack(side="left", padx=(0, 4))
        ttk.Label(row, text="to").pack(side="left", padx=(0, 4))
        ttk.Combobox(
            row, textvariable=self.end_var,
            values=times, state="readonly", width=7,
        ).pack(side="left")
        self._toggle_disruption()

        ttk.Button(
            panel, text="Repair and compare with regeneration",
            command=self._repair,
        ).pack(fill="x", pady=(0, 11))

        view_frame = ttk.LabelFrame(panel, text="4. Display timetable", padding=9)
        view_frame.pack(fill="x", pady=(0, 8))
        self.view_var = tk.StringVar(value="Original")
        self.view_combo = ttk.Combobox(
            view_frame, textvariable=self.view_var, values=(),
            state="readonly", width=29,
        )
        self.view_combo.pack(fill="x")
        self.view_combo.bind("<<ComboboxSelected>>", self._display_selected_view)

        self.status_var = tk.StringVar(value="Select courses and generate a timetable.")
        ttk.Label(
            panel, textvariable=self.status_var, wraplength=300,
            foreground="#334155",
        ).pack(fill="x", anchor="w", pady=(2, 8))

        self.details = tk.Text(
            panel, height=10, width=41, wrap="word", font=("Consolas", 9),
            state="disabled", background="#F8FAFC", relief="flat",
        )
        self.details.pack(fill="both", expand=True)
        self._set_details("No timetable generated yet.")

    def _create_timetable(self) -> None:
        outer = ttk.Frame(self.root, padding=(0, 12, 12, 12))
        outer.grid(row=0, column=1, sticky="nsew")
        outer.rowconfigure(1, weight=1)
        outer.columnconfigure(0, weight=1)
        ttk.Label(
            outer, text="Weekly timetable", font=("Segoe UI", 16, "bold"),
        ).grid(row=0, column=0, sticky="w", pady=(0, 8))
        self.canvas = tk.Canvas(outer, background="white", highlightthickness=1,
                                highlightbackground="#CBD5E1")
        self.canvas.grid(row=1, column=0, sticky="nsew")
        vbar = ttk.Scrollbar(outer, orient="vertical", command=self.canvas.yview)
        vbar.grid(row=1, column=1, sticky="ns")
        hbar = ttk.Scrollbar(outer, orient="horizontal", command=self.canvas.xview)
        hbar.grid(row=2, column=0, sticky="ew")
        self.canvas.configure(yscrollcommand=vbar.set, xscrollcommand=hbar.set)
        ttk.Label(
            outer,
            text="Orange outlines = changed sections. Each linked lecture/lab is shown separately.",
        ).grid(row=3, column=0, sticky="w", pady=(8, 0))

    def _set_details(self, text: str) -> None:
        self.details.configure(state="normal")
        self.details.delete("1.0", tk.END)
        self.details.insert("1.0", text)
        self.details.configure(state="disabled")

    def _toggle_disruption(self) -> None:
        if self.mode_var.get() == "section":
            self.time_frame.pack_forget()
            self.section_frame.pack(fill="x", pady=(7, 0))
        else:
            self.section_frame.pack_forget()
            self.time_frame.pack(fill="x", pady=(7, 0))

    def _get_requested(self) -> list[str]:
        requested = [self.course_ids[index] for index in self.course_list.curselection()]
        if not 1 <= len(requested) <= 8:
            raise ValueError("Select between 1 and 8 courses before generating.")
        return requested

    def _get_preferences(self) -> Preferences:
        hour, minute = map(int, self.early_var.get().split(":"))
        return Preferences(
            avoid_classes_before=60 * hour + minute,
            preferred_days_off=tuple(day for day in DAYS if self.day_vars[day].get()),
            preferred_max_gap_minutes=int(self.gap_var.get()),
        )

    def _generate(self) -> None:
        try:
            requested = self._get_requested()
            preferences = self._get_preferences()
            self.status_var.set("Generating the best preference score...")
            self.root.update_idletasks()
            result = solve_preferred_schedule(self.catalog, requested, preferences)
        except ValueError as exc:
            messagebox.showerror("Invalid input", str(exc))
            return
        self.requested = requested
        self.repair_result = None
        self.regeneration_result = None
        self.original = result.schedule
        if result.schedule is None:
            self.views = {}
            self.view_combo.configure(values=())
            self._draw_timetable({})
            self.status_var.set("No conflict-free timetable exists for this selection.")
            self._set_details("No feasible timetable was found.")
            return

        self.views = {"Original": result.schedule}
        self.view_combo.configure(values=("Original",))
        self.view_var.set("Original")
        section_ids = [result.schedule[course_id] for course_id in requested]
        self.option_combo.configure(values=section_ids)
        self.option_var.set(section_ids[min(1, len(section_ids) - 1)])
        self.status_var.set("Timetable generated. Introduce a disruption to compare repairs.")
        self._set_details(
            f"ORIGINAL TIMETABLE\n"
            f"Preference penalty: {result.score.total}\n"
            f"Assignments attempted: {result.nodes_explored}\n"
            f"Validation errors: 0\n\n"
            + "\n".join(f"{cid}: {result.schedule[cid]}" for cid in requested)
        )
        self._draw_timetable(result.schedule)

    def _repair(self) -> None:
        if self.original is None:
            messagebox.showinfo("Generate first", "Generate an original timetable first.")
            return
        try:
            if self._get_requested() != self.requested:
                raise ValueError("Course selections changed. Generate a new timetable first.")
            preferences = self._get_preferences()
            unavailable: set[str] = set()
            blocked = []
            if self.mode_var.get() == "section":
                option_id = self.option_var.get()
                if option_id not in self.original.values():
                    raise ValueError("Choose a section from the original timetable.")
                unavailable.add(option_id)
                disruption_text = f"Unavailable section: {option_id}"
            else:
                block = create_time_block(
                    self.block_day_var.get(), self.start_var.get(), self.end_var.get()
                )
                blocked.append(block)
                disruption_text = (
                    f"Blocked time: {block.day} "
                    f"{format_time(block.start)}–{format_time(block.end)}"
                )
            self.status_var.set("Searching for repair and regeneration...")
            self.root.update_idletasks()
            repair = repair_timetable(
                self.catalog, self.requested, self.original, preferences,
                unavailable_options=unavailable, blocked_meetings=blocked,
            )
            regenerated = solve_preferred_schedule(
                self.catalog, self.requested, preferences,
                unavailable_options=unavailable, blocked_meetings=blocked,
            )
        except ValueError as exc:
            messagebox.showerror("Invalid disruption", str(exc))
            return

        self.repair_result = repair
        self.regeneration_result = regenerated
        self.views = {"Original": self.original}
        lines = [disruption_text, ""]
        for name, result in (("Repair", repair), ("Regeneration", regenerated)):
            lines.append(name.upper())
            if result.schedule is None:
                lines.append("No feasible timetable found.")
            else:
                self.views[name] = result.schedule
                errors = validate_schedule(
                    self.catalog, self.requested, result.schedule,
                    unavailable_options=unavailable, blocked_meetings=blocked,
                )
                changes = count_changed_sections(
                    self.requested, self.original, result.schedule
                )
                lines.extend((
                    f"Changed selections: {changes}",
                    f"Preference penalty: {result.score.total}",
                    f"Assignments attempted: {result.nodes_explored}",
                    f"Validation errors: {len(errors)}",
                ))
                if name == "Repair":
                    lines.append(f"Bound-based prunes: {result.branches_pruned}")
                for course_id in self.requested:
                    before = self.original[course_id]
                    after = result.schedule[course_id]
                    if before != after:
                        lines.append(f"  {course_id}: {before} -> {after}")
            lines.append("")
        self._set_details("\n".join(lines))
        self.view_combo.configure(values=tuple(self.views))
        self.view_var.set("Repair" if "Repair" in self.views else "Original")
        self._display_selected_view()
        if repair.schedule is None:
            self.status_var.set("No valid repair exists under this disruption.")
        else:
            self.status_var.set(
                f"Repair changed {repair.changed_courses} of {len(self.requested)} courses. "
                "Choose a view to compare."
            )

    def _display_selected_view(self, _event=None) -> None:
        name = self.view_var.get()
        if name in self.views:
            original = self.original if name != "Original" else None
            self._draw_timetable(self.views[name], original)

    def _draw_timetable(
        self,
        schedule: dict[str, str],
        original: dict[str, str] | None = None,
    ) -> None:
        self.canvas.delete("all")
        blocks = build_timetable_blocks(self.catalog, schedule, original)
        start_hour = min(8, min((block.start // 60 for block in blocks), default=8))
        end_hour = max(18, max(((block.end + 59) // 60 for block in blocks), default=18))
        top, left, day_width, pixels_per_hour = 52, 70, 165, 60
        total_width = left + len(DAYS) * day_width + 8
        total_height = top + (end_hour - start_hour) * pixels_per_hour + 12
        self.canvas.configure(scrollregion=(0, 0, total_width, total_height))

        for index, day in enumerate(DAYS):
            x0 = left + index * day_width
            self.canvas.create_rectangle(
                x0, 0, x0 + day_width, top,
                fill="#EAF0F7", outline="#CBD5E1"
            )
            self.canvas.create_text(
                x0 + day_width / 2, top / 2, text=day,
                font=("Segoe UI", 12, "bold"), fill="#0F172A",
            )
            self.canvas.create_line(x0, top, x0, total_height, fill="#CBD5E1")
        self.canvas.create_line(total_width - 8, top, total_width - 8,
                                total_height, fill="#CBD5E1")

        for hour in range(start_hour, end_hour + 1):
            y = top + (hour - start_hour) * pixels_per_hour
            self.canvas.create_line(left, y, total_width - 8, y, fill="#CBD5E1")
            self.canvas.create_text(left - 9, y, text=format_time(hour * 60),
                                    anchor="e", font=("Segoe UI", 9), fill="#475569")
            if hour < end_hour:
                half = y + pixels_per_hour / 2
                self.canvas.create_line(left, half, total_width - 8, half,
                                        fill="#E2E8F0", dash=(3, 4))

        for block in blocks:
            day_index = DAYS.index(block.day)
            x0 = left + day_index * day_width + 5
            x1 = x0 + day_width - 10
            y0 = top + (block.start - 60 * start_hour) * pixels_per_hour / 60 + 2
            y1 = top + (block.end - 60 * start_hour) * pixels_per_hour / 60 - 2
            color = COLORS[self.requested.index(block.course_id) % len(COLORS)] \
                if block.course_id in self.requested else COLORS[day_index % len(COLORS)]
            self.canvas.create_rectangle(
                x0, y0, x1, y1, fill=color,
                outline="#EA580C" if block.changed else "#64748B",
                width=3 if block.changed else 1,
            )
            duration = y1 - y0
            label = f"{block.course_id}  {block.component}"
            if duration >= 43:
                label += f"\n{format_time(block.start)}–{format_time(block.end)}"
            self.canvas.create_text(
                (x0 + x1) / 2, (y0 + y1) / 2,
                text=label, font=("Segoe UI", 9, "bold"),
                fill="#172554", width=day_width - 16, justify="center",
            )


def main() -> None:
    root = tk.Tk()
    SmartScheduleGUI(root)
    root.mainloop()


if __name__ == "__main__":
    main()
