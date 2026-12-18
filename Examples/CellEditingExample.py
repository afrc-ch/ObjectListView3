"""Run with .venv/bin/python Examples/CellEditingExample.py.

On macOS, open and dismiss the Owner and Done menus without selecting anything.
Check that the editor stays open. Select a value, then click the outside field.
Look for a single commit with the selected value. Try changing one segment of
Due, tabbing between cells, and switching applications mid-edit. Compare the
destination at focus loss with the actual focus after the event.
"""

from dataclasses import dataclass
from datetime import date, timedelta

import wx

from ObjectListView3 import (
    ColumnDefn,
    EVT_CELL_EDIT_FINISHED,
    EVT_CELL_EDIT_STARTING,
    FastObjectListView,
)
from ObjectListView3.CellEditor import DateEditor


class CellEditingFrame(wx.Frame):
    def __init__(self):
        super().__init__(None, title="ObjectListView - Cell editing", size=(1040, 590))
        panel = wx.Panel(self)
        layout = wx.BoxSizer(wx.VERTICAL)
        panel.SetSizer(layout)
        layout.Add(
            wx.StaticText(
                panel,
                label="Double-click to edit. Enter commits, Escape cancels, Tab moves to the next cell.",
            ),
            0,
            wx.ALL,
            12,
        )
        self.table = FastObjectListView(
            panel,
            style=wx.LC_REPORT | wx.SUNKEN_BORDER,
            cellEditMode=FastObjectListView.CELLEDIT_DOUBLECLICK,
        )
        self.table.SetColumns(
            [
                ColumnDefn("Task", "left", 240, "title", isSpaceFilling=True),
                ColumnDefn(
                    "Owner", "left", 165, "owner", autoCompleteComboBoxCellEditor=True
                ),
                ColumnDefn("Priority", "right", 85, "priority"),
                ColumnDefn("Done", "left", 100, "done"),
                ColumnDefn(
                    "Due",
                    "left",
                    160,
                    "due",
                    cellEditorCreator=lambda olv, row, col: DateEditor(olv),
                ),
                ColumnDefn(
                    "Location",
                    "left",
                    180,
                    "location",
                    cellEditorCreator=lambda olv, row, col: CompositeTextEditor(olv),
                ),
            ]
        )
        today = date.today()
        self.table.SetObjects(
            [
                Task("Book meeting room", "Alice", 1, True, today, "Main hall"),
                Task(
                    "Confirm speakers",
                    "Ben",
                    2,
                    False,
                    today + timedelta(days=1),
                    "West wing",
                ),
                Task(
                    "Send invitations",
                    "Clara",
                    1,
                    False,
                    today + timedelta(days=2),
                    "North foyer",
                ),
                Task(
                    "Print name badges",
                    "Alice",
                    3,
                    False,
                    today + timedelta(days=5),
                    "South annex",
                ),
                Task(
                    "Check microphones",
                    "Ben",
                    2,
                    False,
                    today + timedelta(days=6),
                    "East room",
                ),
            ]
        )
        layout.Add(self.table, 1, wx.EXPAND | wx.LEFT | wx.RIGHT, 12)
        self.outside = wx.TextCtrl(panel)
        self.outside.SetHint("Click here to move focus outside the table")
        layout.Add(self.outside, 0, wx.EXPAND | wx.ALL, 12)
        layout.Add(wx.StaticText(panel, label="Edit and focus events"), 0, wx.LEFT, 12)
        self.log = wx.TextCtrl(panel, style=wx.TE_MULTILINE | wx.TE_READONLY)
        layout.Add(self.log, 1, wx.EXPAND | wx.ALL, 12)

        self.table.Bind(EVT_CELL_EDIT_STARTING, self.on_start)
        self.table.Bind(EVT_CELL_EDIT_FINISHED, self.on_finish)

    def cell(self, event):
        return (
            f"Row {event.rowIndex + 1}, {self.table.columns[event.subItemIndex].title}"
        )

    def describe(self, window):
        if window is self.outside:
            return "outside field"
        if window is self.table:
            return "table"
        return type(window).__name__ if window else "unknown"

    def on_start(self, event):
        event.Skip()
        editor = event.editor
        self.log.AppendText(
            f"{self.cell(event)}: {type(editor).__name__} opened with {event.cellValue!r}\n"
        )
        for target in (editor, *editor.GetChildren()):
            target.Bind(wx.EVT_SET_FOCUS, self.on_focus)
            target.Bind(wx.EVT_KILL_FOCUS, self.on_blur)

    def on_focus(self, event):
        event.Skip()
        self.log.AppendText(
            f"  Focus gained by {self.describe(event.GetEventObject())}\n"
        )

    def on_blur(self, event):
        event.Skip()
        destination = self.describe(event.GetWindow())
        current = self.describe(wx.Window.FindFocus())
        self.log.AppendText(
            f"  Focus lost by {self.describe(event.GetEventObject())}. Destination: {destination}. FindFocus: {current}\n"
        )
        wx.CallAfter(self.log_focus)

    def log_focus(self):
        if self and self.log:
            self.log.AppendText(
                f"  After event: {self.describe(wx.Window.FindFocus())}\n"
            )

    def on_finish(self, event):
        event.Skip()
        action = "cancelled" if event.userCancelled else "committed"
        value = self.table.columns[event.subItemIndex].GetValue(event.rowModel)
        self.log.AppendText(
            f"{self.cell(event)}: {action}. Model: {value!r} ({type(value).__name__})\n"
        )


class CompositeTextEditor(wx.Panel):
    def __init__(self, parent):
        super().__init__(parent)
        self.first = wx.TextCtrl(self, style=wx.TE_PROCESS_ENTER | wx.TE_PROCESS_TAB)
        self.second = wx.TextCtrl(self, style=wx.TE_PROCESS_ENTER | wx.TE_PROCESS_TAB)
        sizer = wx.BoxSizer(wx.HORIZONTAL)
        sizer.Add(self.first, 1, wx.EXPAND)
        sizer.Add(self.second, 1, wx.EXPAND)
        self.SetSizer(sizer)

    def SetValue(self, value):
        first, _, second = (value or "").partition(" ")
        self.first.SetValue(first)
        self.second.SetValue(second)

    def GetValue(self):
        first = self.first.GetValue().strip()
        second = self.second.GetValue().strip()
        return f"{first} {second}".strip()

    def SetFocus(self):
        self.first.SetFocus()


@dataclass
class Task:
    title: str
    owner: str
    priority: int
    done: bool
    due: date
    location: str


if __name__ == "__main__":
    app = wx.App()
    if hasattr(app, "SetAppearance"):
        app.SetAppearance(wx.App.Appearance.Light)
    frame = CellEditingFrame()
    frame.Show()
    app.MainLoop()
