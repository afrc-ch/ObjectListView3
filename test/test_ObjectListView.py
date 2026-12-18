from . import wtc
import contextlib
import unittest
import unittest.mock
import wx
print(wx.VERSION_STRING)
import datetime
import time

from ObjectListView3 import ObjectListView, FastObjectListView, VirtualObjectListView, GroupListView, ColumnDefn, EVT_SORT, Filter


class Person:

    def __init__(self, name, birthdate, sex):
        self.name = name
        self.birthdate = birthdate
        self.sex = sex

    def age(self):
        return datetime.datetime.now().year - self.birthdate.year

personColumns = [
    ("Name", "left", -1, "name"),
    ("Age", "right", -1, "age"),
    ColumnDefn("Birthdate", "left", 100, "birthdate"),
    ColumnDefn("Sex", "centre", -1, "sex", isSpaceFilling=True),
]

persons = [
    Person("Alex Bawling", datetime.datetime(1955, 1, 2), "Male"),
    Person("Cindy Dawn", datetime.datetime(1967, 3, 4), "Female"),
    Person("Eric Fandango", datetime.datetime(1957, 5, 6), "Male"),
    Person("Ginger Hawk", datetime.datetime(1977, 7, 8), "Female"),
    Person("Ian Janide", datetime.datetime(1931, 9, 10), "Male"),
    Person("Zoe Meliko", datetime.datetime(1974, 9, 10), "Female"),
    Person("ae cummings", datetime.datetime(1944, 9, 10), "Male"),
]


def loadOLV(olv):
    """Load the OLV with columns and data."""
    olv.SetColumns(personColumns)
    olv.SetObjects(persons)


class TestObjectListView(wtc.WidgetTestCase):

    """
    Setup of all base tests used for all types of ObjectListView's and do test the
    normal ObjectListView.

    The other ObjectListView tests just override setUp to create the appropriate ListView.
    """

    def setUp(self):
        super(TestObjectListView, self).setUp()

        panel = wx.Panel(self.frame, -1)
        self.objectListView = ObjectListView(
            panel, -1, style=wx.LC_REPORT | wx.SUNKEN_BORDER)
        sizerPanel = wx.BoxSizer(wx.VERTICAL)
        sizerPanel.Add(self.objectListView, 1, wx.ALL | wx.EXPAND, 4)
        panel.SetSizer(sizerPanel)

        sizerFrame = wx.BoxSizer(wx.VERTICAL)
        sizerFrame.Add(panel, 1, wx.ALL | wx.EXPAND, 4)
        self.frame.SetSizer(sizerFrame)

        loadOLV(self.objectListView)

    def testInitialState(self):
        self.objectListView.ClearAll()
        self.assertEqual(self.objectListView.GetColumnCount(), 0)
        self.assertEqual(self.objectListView.GetItemCount(), 0)
        self.assertEqual(len(self.objectListView.modelObjects), 0)
        loadOLV(self.objectListView)

    def testBasicState(self):
        self.assertEqual(
            self.objectListView.GetColumnCount(),
            len(personColumns))
        self.assertEqual(self.objectListView.GetItemCount(), len(persons))

    def testSelectObject(self):
        self.objectListView.SelectObject(persons[0])
        self.assertEqual(self.objectListView.GetSelectedObject(), persons[0])

        males = [x for x in persons if x.sex == "Male"]
        self.objectListView.SelectObjects(males)
        self.assertEqual(
            set(self.objectListView.GetSelectedObjects()),
            set(males))

    def testSelectAll(self):
        self.objectListView.SelectAll()
        for i in range(0, self.objectListView.GetItemCount()):
            self.assertTrue(self.objectListView.IsSelected(i))

    def testDeSelectAll(self):
        self.objectListView.SelectAll()
        self.objectListView.DeselectAll()
        for i in range(0, self.objectListView.GetItemCount()):
            self.assertFalse(self.objectListView.IsSelected(i))

    def testGetSelectedObject(self):
        self.objectListView.SelectAll()
        self.assertEqual(self.objectListView.GetSelectedObject(), None)

        self.objectListView.DeselectAll()
        self.assertEqual(self.objectListView.GetSelectedObject(), None)

        self.objectListView.SelectObject(persons[0])
        self.assertEqual(self.objectListView.GetSelectedObject(), persons[0])

        self.objectListView.SelectObject(persons[1], False)
        self.assertEqual(self.objectListView.GetSelectedObject(), None)

    def testGetSelectedObjects(self):
        self.objectListView.SelectAll()
        self.assertEqual(
            set(self.objectListView.GetSelectedObjects()),
            set(persons))

        self.objectListView.SelectObject(persons[0])
        self.assertEqual(len(self.objectListView.GetSelectedObjects()), 1)

        self.objectListView.DeselectAll()
        self.assertEqual(len(self.objectListView.GetSelectedObjects()), 0)

    def testRefresh(self):
        rowIndex = 1
        primaryColumn = self.objectListView.GetPrimaryColumnIndex()
        person = self.objectListView[rowIndex]
        nameInList = self.objectListView.GetItem(
            rowIndex,
            primaryColumn).GetText()
        self.assertEqual(nameInList, person.name)

        person.name = "Some different name"
        self.assertNotEqual(nameInList, person.name)

        self.objectListView.RefreshObject(person)
        self.assertEqual(
            self.objectListView.GetItem(
                rowIndex,
                primaryColumn).GetText(),
            person.name)
        person.name = nameInList

    def testSorting(self):
        self.objectListView.SortBy(0, False)
        self.assertEqual(
            self.objectListView.GetItem(0).GetText(),
            "Zoe Meliko")
        self.objectListView.SortBy(0, True)
        self.assertEqual(
            self.objectListView.GetItem(0).GetText(),
            "ae cummings")
        self.objectListView.SortBy(2, False)
        self.assertEqual(
            self.objectListView.GetItem(0).GetText(),
            "Ginger Hawk")
        self.objectListView.SortBy(2, True)
        self.assertEqual(
            self.objectListView.GetItem(0).GetText(),
            "Ian Janide")

    def testColumnResizing(self):
        self.frame.SetSize(wx.Size(600, 400))
        self.frame.Layout()
        self.objectListView.SendSizeEvent()
        wx.GetApp().Yield()

        widths = [
            self.objectListView.GetColumnWidth(i)
            for i in range(len(self.objectListView.columns))]
        self.frame.SetSize(self.frame.GetSize() + wx.Size(100, 100))
        self.frame.Layout()
        self.objectListView.SendSizeEvent()
        wx.GetApp().Yield()

        # The space filling columns should have increased in width, but the
        # others should be the same
        for (colIndex, oldWidth) in enumerate(widths):
            if self.objectListView.columns[colIndex].isSpaceFilling:
                self.assertTrue(
                    oldWidth < self.objectListView.GetColumnWidth(colIndex))
            else:
                self.assertEqual(
                    oldWidth,
                    self.objectListView.GetColumnWidth(colIndex))

    def testEditing(self):
        rowIndex = 1
        primaryColumnIndex = self.objectListView.GetPrimaryColumnIndex()
        self.objectListView.cellEditMode = ObjectListView.CELLEDIT_F2ONLY
        # self.objectListView.SortBy(primaryColumnIndex+1)

        originalName = self.objectListView[rowIndex].name
        self.assertEqual(
            self.objectListView.GetItem(
                rowIndex,
                primaryColumnIndex).GetText(),
            originalName)
        self.objectListView.DeselectAll()
        self.objectListView.SetItemState(
            rowIndex,
            wx.LIST_STATE_SELECTED | wx.LIST_STATE_FOCUSED,
            wx.LIST_STATE_SELECTED | wx.LIST_STATE_FOCUSED)

        # Fake an F2, change the value of the edit, and then fake a Return to
        # commit the change
        evt = wx.KeyEvent(wx.EVT_CHAR.evtType[0])
        evt.m_keyCode = wx.WXK_F2
        self.objectListView._HandleChar(evt)
        self.objectListView.StartCellEdit(rowIndex, primaryColumnIndex)
        self.objectListView.cellEditor.SetValue("new name for X")
        self.objectListView.FinishCellEdit()
        evt.m_keyCode = wx.WXK_RETURN
        self.objectListView._HandleChar(evt)
        self.assertEqual(
            self.objectListView.GetItem(
                rowIndex,
                primaryColumnIndex).GetText(),
            "new name for X")

        # Put the original value back
        evt.m_keyCode = wx.WXK_F2
        self.objectListView._HandleChar(evt)
        self.objectListView.StartCellEdit(rowIndex, primaryColumnIndex)
        self.objectListView.cellEditor.SetValue(originalName)
        self.objectListView.FinishCellEdit()
        evt.m_keyCode = wx.WXK_RETURN
        self.objectListView._HandleChar(evt)
        self.assertEqual(
            self.objectListView.GetItem(
                rowIndex,
                primaryColumnIndex).GetText(),
            originalName)

    def testLackOfCheckboxes(self):
        self.objectListView.InstallCheckStateColumn(None)

        firstObject = self.objectListView[0]
        self.assertIn(self.objectListView.IsChecked(firstObject), (None, False))

        self.assertEqual(self.objectListView.GetCheckedObjects(), list())

        self.objectListView.Check(firstObject)
        self.assertIn(self.objectListView.IsChecked(firstObject), (None, False))

    def testCreateCheckStateColumn(self):
        self.objectListView.InstallCheckStateColumn(None)

        firstObject = self.objectListView[0]
        self.assertIn(self.objectListView.IsChecked(firstObject), (False, None))

        self.objectListView.CreateCheckStateColumn()
        self.objectListView.Check(firstObject)
        self.assertEqual(self.objectListView.IsChecked(firstObject), True)

    def testAutoCheckboxes(self):
        col = ColumnDefn("Check")
        self.objectListView.AddColumnDefn(col)
        self.assertTrue(col.checkStateGetter is None)
        self.assertTrue(col.checkStateSetter is None)

        self.objectListView.InstallCheckStateColumn(col)
        self.assertTrue(col.checkStateGetter is not None)
        self.assertTrue(col.checkStateSetter is not None)

        object = self.objectListView[0]
        self.assertEqual(self.objectListView.IsChecked(object), False)

        self.objectListView.Check(object)
        self.assertEqual(self.objectListView.IsChecked(object), True)

    def testCheckboxes(self):
        def myGetter(modelObject):
            return getattr(modelObject, "isChecked", False)

        def mySetter(modelObject, newValue):
            modelObject.isChecked = newValue
        self.objectListView.SetImageLists()
        col = ColumnDefn(
            "Check",
            checkStateGetter=myGetter,
            checkStateSetter=mySetter)
        self.objectListView.AddColumnDefn(col)
        self.assertEqual(self.objectListView.checkStateColumn, col)

        firstObject = self.objectListView[1]
        lastObject = self.objectListView[4]
        self.assertEqual(self.objectListView.IsChecked(firstObject), False)
        self.assertEqual(self.objectListView.IsChecked(lastObject), False)

        self.objectListView.Check(firstObject)
        self.assertEqual(self.objectListView.IsChecked(firstObject), True)
        self.assertEqual(self.objectListView.IsChecked(lastObject), False)

        self.objectListView.Check(lastObject)
        self.assertEqual(self.objectListView.IsChecked(firstObject), True)
        self.assertEqual(self.objectListView.IsChecked(lastObject), True)
        if not isinstance(self.objectListView, VirtualObjectListView):
            self.assertEqual(
                set(self.objectListView.GetCheckedObjects()),
                set([firstObject, lastObject]))

        self.objectListView.Uncheck(firstObject)
        self.assertEqual(self.objectListView.IsChecked(firstObject), False)
        self.assertEqual(self.objectListView.IsChecked(lastObject), True)

        self.objectListView.ToggleCheck(lastObject)
        self.assertEqual(self.objectListView.IsChecked(firstObject), False)
        self.assertEqual(self.objectListView.IsChecked(lastObject), False)

    def testNoAlternateColours(self):
        # When there is no alternate colors, each row's background colour
        # should be invalid
        self.objectListView.useAlternateBackColors = False
        self.objectListView.RepopulateList()
        bkgdColours = [
            self.getBackgroundColour(i).GetIM()
            for i in range(self.objectListView.GetItemCount())]
        self.assertFalse(
            self.objectListView.oddRowsBackColor.GetIM() in set(bkgdColours))
        self.assertFalse(
            self.objectListView.evenRowsBackColor.GetIM() in set(bkgdColours))

    def testAlternateColours(self):
        self.objectListView.useAlternateBackColors = True
        self.objectListView.RepopulateList()
        for i in range(self.objectListView.GetItemCount()):
            if i & 1:
                self.assertEqual(
                    self.objectListView.oddRowsBackColor,
                    self.getBackgroundColour(i))
            else:
                self.assertEqual(
                    self.objectListView.evenRowsBackColor,
                    self.getBackgroundColour(i))

    def getBackgroundColour(self, i):
        # There is no consistent way to get the background color of an item (i.e. one that
        # works on both normal and virtual lists) so we have to split this into a method
        # so we can change it for a virtual list
        return self.objectListView.GetItemBackgroundColour(i)

    def testEmptyListMsg(self):
        self.objectListView.SetObjects(None)
        self.assertTrue(self.objectListView.stEmptyListMsg.IsShown())

        self.objectListView.SetObjects(persons)
        self.assertFalse(self.objectListView.stEmptyListMsg.IsShown())

    def testFilteringHead(self):
        self.objectListView.SetFilter(Filter.Head(1))
        self.objectListView.SetObjects(persons)
        self.assertEqual(len(self.objectListView.GetFilteredObjects()), 1)
        self.assertEqual(
            self.objectListView.GetFilteredObjects()[0],
            persons[0])

        self.objectListView.SetFilter(None)

    def testFilteringTail(self):
        self.objectListView.SetFilter(Filter.Tail(1))
        self.objectListView.SetObjects(persons)
        # The group list will have a group header at row 0 so skip it
        if isinstance(self.objectListView, GroupListView):
            firstDataIndex = 1
        else:
            firstDataIndex = 0
        self.assertEqual(len(self.objectListView.GetFilteredObjects()), 1)
        self.assertEqual(
            self.objectListView.GetFilteredObjects()[0],
            persons[-1])

        self.objectListView.SetFilter(None)

    def testFilteringPredicate(self):
        males = [x for x in persons if x.sex == "Male"]
        self.objectListView.SetFilter(
            Filter.Predicate(
                lambda person: person.sex == "Male"))
        self.objectListView.SetSortColumn(personColumns[-1])
        self.objectListView.SetObjects(persons)

        self.assertEqual(
            set(self.objectListView.GetFilteredObjects()),
            set(males))

        self.objectListView.SetFilter(None)

    def testFilteringTextSearch(self):
        containsF = [
            x for x in persons
            if "f" in x.sex.lower() or "f" in x.name.lower()]

        self.objectListView.SetFilter(
            Filter.TextSearch(
                self.objectListView,
                text="f"))
        self.objectListView.SetObjects(persons)
        self.assertEqual(
            set(self.objectListView.GetFilteredObjects()),
            set(containsF))

        self.objectListView.SetFilter(None)

    def testFilteringChain(self):
        filterMale = Filter.Predicate(lambda person: person.sex == "Male")
        filterContainsF = Filter.TextSearch(self.objectListView, text="f")
        self.objectListView.SetFilter(
            Filter.Chain(
                filterMale,
                filterContainsF))
        self.objectListView.SetObjects(persons)
        self.assertEqual(len(self.objectListView.GetFilteredObjects()), 1)
        self.assertEqual(
            self.objectListView.GetFilteredObjects()[0].name,
            "Eric Fandango")

        self.objectListView.SetFilter(None)


class TestFastObjectListView(TestObjectListView):

    def setUp(self):
        super(TestFastObjectListView, self).setUp()

        panel = wx.Panel(self.frame, -1)
        self.objectListView = FastObjectListView(
            panel, -1, style=wx.LC_REPORT | wx.SUNKEN_BORDER)
        sizerPanel = wx.BoxSizer(wx.VERTICAL)
        sizerPanel.Add(self.objectListView, 1, wx.ALL | wx.EXPAND, 4)
        panel.SetSizer(sizerPanel)

        sizerFrame = wx.BoxSizer(wx.VERTICAL)
        sizerFrame.Add(panel, 1, wx.ALL | wx.EXPAND, 4)
        self.frame.SetSizer(sizerFrame)

        loadOLV(self.objectListView)

    #-------------------------------------------------------------------------
    # Override inherited tests

    def getBackgroundColour(self, i):
        # There is no direct way to get the background colour of an item in a virtual
        # list, so we have to cheat by approximating the process of building a
        # list item
        attr = self.objectListView.OnGetItemAttr(i)
        if attr is None or not attr.HasBackgroundColour():
            # this returns an invalid color
            return self.objectListView.GetItemBackgroundColour(i)
        else:
            return attr.GetBackgroundColour()


class TestVirtualObjectListView(TestObjectListView):

    def setUp(self):
        super(TestVirtualObjectListView, self).setUp()

        panel = wx.Panel(self.frame, -1)
        self.objectListView = VirtualObjectListView(
            panel, -1, style=wx.LC_REPORT | wx.SUNKEN_BORDER)
        sizerPanel = wx.BoxSizer(wx.VERTICAL)
        sizerPanel.Add(self.objectListView, 1, wx.ALL | wx.EXPAND, 4)
        panel.SetSizer(sizerPanel)

        sizerFrame = wx.BoxSizer(wx.VERTICAL)
        sizerFrame.Add(panel, 1, wx.ALL | wx.EXPAND, 4)
        self.frame.SetSizer(sizerFrame)

        loadOLV(self.objectListView)
        # need to set item count for this one
        self.objectListView.SetItemCount(len(persons))

        self.objectListView.SetObjectGetter(lambda i: persons[i])
        self.objectListView.Bind(EVT_SORT, self._handleSort)

    def _handleSort(self, evt):
        col = evt.objectListView.columns[evt.sortColumnIndex]

        def _getLowerCaseSortValue(x):
            value = col.GetValue(x)
            if isinstance(value, str):
                return value.lower()
            else:
                return value

        persons.sort(
            key=_getLowerCaseSortValue,
            reverse=(
                not evt.sortAscending))
        evt.objectListView.RefreshObjects()

    #-------------------------------------------------------------------------
    # Override inherited tests

    def getBackgroundColour(self, i):
        # There is no direct way to get the background colour of an item in a virtual
        # list, so we have to cheat by approximating the process of building a
        # list item
        attr = self.objectListView.OnGetItemAttr(i)
        if attr is None or not attr.HasBackgroundColour():
            # this returns an invalid color
            return self.objectListView.GetItemBackgroundColour(i)
        else:
            return attr.GetBackgroundColour()

    def testEmptyListMsg(self):
        self.objectListView.SetItemCount(0)
        self.assertTrue(self.objectListView.stEmptyListMsg.IsShown())

        self.objectListView.SetItemCount(len(persons))
        self.assertFalse(self.objectListView.stEmptyListMsg.IsShown())

    # Virtual lists can't get or set selected objects -- Is this really true?
    # Does it have to be?
    def testSelectObject(self):
        pass

    def testGetSelectedObject(self):
        pass

    def testGetSelectedObjects(self):
        pass

    # Virtual lists can't filter since the model objects are not controlly by
    # it
    def testFilteringHead(self):
        pass

    def testFilteringTail(self):
        pass

    def testFilteringPredicate(self):
        pass

    def testFilteringTextSearch(self):
        pass

    def testFilteringChain(self):
        pass


class TestGroupObjectListView(TestObjectListView):

    def setUp(self):
        super(TestGroupObjectListView, self).setUp()

        panel = wx.Panel(self.frame, -1)
        self.objectListView = GroupListView(
            panel, -1, style=wx.LC_REPORT | wx.SUNKEN_BORDER)
        sizerPanel = wx.BoxSizer(wx.VERTICAL)
        sizerPanel.Add(self.objectListView, 1, wx.ALL | wx.EXPAND, 4)
        panel.SetSizer(sizerPanel)

        sizerFrame = wx.BoxSizer(wx.VERTICAL)
        sizerFrame.Add(panel, 1, wx.ALL | wx.EXPAND, 4)
        self.frame.SetSizer(sizerFrame)

        loadOLV(self.objectListView)

    #-------------------------------------------------------------------------
    # Override inherited tests

    def testBasicState(self):
        self.assertEqual(
            self.objectListView.GetColumnCount(),
            len(personColumns) + 1)
        self.assertEqual(
            self.objectListView.GetItemCount(),
            len(persons) + len(self.objectListView.groups) * 2 - 1)

    def testSorting(self):
        # Sorting within a GroupListView is completely different from an
        # ObjectListView
        pass

    def testSelectAll(self):
        self.objectListView.SelectAll()
        for i in range(0, self.objectListView.GetItemCount()):
            if self.objectListView.GetObjectAt(i):
                self.assertTrue(self.objectListView.IsSelected(i))

    def testAlternateColours(self):
        # Not ever row has alternate colours -- only those for model objects
        self.objectListView.useAlternateBackColors = True
        self.objectListView.RepopulateList()
        for i in range(self.objectListView.GetItemCount()):
            if self.objectListView.GetObjectAt(i):
                if i & 1:
                    self.assertEqual(
                        self.objectListView.oddRowsBackColor,
                        self.getBackgroundColour(i))
                else:
                    self.assertEqual(
                        self.objectListView.evenRowsBackColor,
                        self.getBackgroundColour(i))

    def getBackgroundColour(self, i):
        # There is no direct way to get the background colour of an item in a virtual
        # list, so we have to cheat by approximating the process of building a
        # list item
        attr = self.objectListView.OnGetItemAttr(i)
        if attr is None or not attr.HasBackgroundColour():
            # this returns an invalid color
            return self.objectListView.GetItemBackgroundColour(i)
        else:
            return attr.GetBackgroundColour()


def _row_hit_test_y(item_rect):
    # Before wxPython 4.4.0 (wxWidgets 3.4.0), wxGenericListCtrl.HitTest
    # expected y relative to the list body instead of including the header.
    if wx.Platform != "__WXMSW__" and wx.VERSION < (4, 4):
        return item_rect.height // 2
    return item_rect.y + item_rect.height // 2


class TestObjectListViewWithoutImageList(wtc.WidgetTestCase):

    def setUp(self):
        super(TestObjectListViewWithoutImageList, self).setUp()

        panel = wx.Panel(self.frame, -1)
        self.objectListView = ObjectListView(
            panel,
            -1,
            style=wx.LC_REPORT | wx.SUNKEN_BORDER,
            sortable=False,
        )
        sizerPanel = wx.BoxSizer(wx.VERTICAL)
        sizerPanel.Add(self.objectListView, 1, wx.ALL | wx.EXPAND, 4)
        panel.SetSizer(sizerPanel)

        sizerFrame = wx.BoxSizer(wx.VERTICAL)
        sizerFrame.Add(panel, 1, wx.ALL | wx.EXPAND, 4)
        self.frame.SetSizer(sizerFrame)

        loadOLV(self.objectListView)
        self.frame.Layout()

    def testHitTestSubItem(self):
        self.assertIsNone(self.objectListView.smallImageList)
        rect = self.objectListView.GetItemRect(0)
        pt = wx.Point(rect.x + 2, _row_hit_test_y(rect))
        self.assertEqual(
            self.objectListView.HitTestSubItem(pt),
            (0, wx.LIST_HITTEST_ONITEMLABEL, 0),
        )

    def testGetImageAtWithNamedImage(self):
        self.assertIsNone(self.objectListView.smallImageList)
        col = ColumnDefn(
            "Name", "left", -1, "name", imageGetter=lambda obj: "icon"
        )
        self.objectListView.SetColumns([col])
        self.objectListView.SetObjects(persons)
        self.assertEqual(self.objectListView.GetImageAt(persons[0], 0), -1)

    def testGetSubItemRectReportView(self):
        self.assertIsNone(self.objectListView.smallImageList)
        imgList = wx.ImageList(16, 16)
        imgList.Add(wx.Bitmap(16, 16))
        wx.ListCtrl.AssignImageList(
            self.objectListView, imgList, wx.IMAGE_LIST_SMALL
        )
        self.objectListView.SetItemImage(0, 0)
        self.assertNotEqual(self.objectListView.GetItem(0, 0).GetImage(), -1)

        self.assertEqual(
            self.objectListView.GetSubItemRect(0, 0, wx.LIST_RECT_LABEL),
            self.objectListView.GetSubItemRect(0, 0, wx.LIST_RECT_BOUNDS),
        )

    def testGetSubItemRectIconView(self):
        self.objectListView.SetSingleStyle(wx.LC_ICON)
        self.assertIsNone(self.objectListView.normalImageList)

        imgList = wx.ImageList(32, 32)
        imgList.Add(wx.Bitmap(32, 32))
        wx.ListCtrl.AssignImageList(
            self.objectListView, imgList, wx.IMAGE_LIST_NORMAL
        )
        self.objectListView.SetItemImage(0, 0)
        self.assertNotEqual(self.objectListView.GetItem(0, 0).GetImage(), -1)

        self.assertEqual(
            self.objectListView.GetSubItemRect(0, 0, wx.LIST_RECT_LABEL),
            self.objectListView.GetSubItemRect(0, 0, wx.LIST_RECT_BOUNDS),
        )


class TestObjectListViewHorizontalScroll(wtc.WidgetTestCase):

    def setUp(self):
        super(TestObjectListViewHorizontalScroll, self).setUp()
        self.frame.SetSize((200, 200))

        panel = wx.Panel(self.frame, -1)
        self.objectListView = ObjectListView(
            panel,
            -1,
            style=wx.LC_REPORT | wx.SUNKEN_BORDER,
        )
        sizerPanel = wx.BoxSizer(wx.VERTICAL)
        sizerPanel.Add(self.objectListView, 1, wx.EXPAND)
        panel.SetSizer(sizerPanel)

        sizerFrame = wx.BoxSizer(wx.VERTICAL)
        sizerFrame.Add(panel, 1, wx.EXPAND)
        self.frame.SetSizer(sizerFrame)

        img_idx = self.objectListView.AddImages(wx.Bitmap(16, 16))
        self.objectListView.SetColumns(
            [
                ColumnDefn("Name", "left", 150, "name"),
                ColumnDefn("Sex", "left", 150, "sex"),
                ColumnDefn(
                    "",
                    "left",
                    100,
                    lambda _obj: "",
                    imageGetter=lambda _obj: img_idx,
                ),
            ]
        )
        self.objectListView.SetObjects(persons)
        self.frame.Layout()
        wx.Yield()

    def _scroll_horizontally(self):
        if wx.Platform == "__WXMSW__":
            self.objectListView.ScrollList(150, 0)
        else:
            # Scrolls 10 15px scroll units, i.e. 150px
            evt = wx.ScrollWinEvent(
                wx.wxEVT_SCROLLWIN_THUMBTRACK, 10, wx.HORIZONTAL
            )
            self.objectListView.GetEventHandler().ProcessEvent(evt)
        wx.Yield()

    def testHitTestSubItemOnIconWhenScrolledHorizontally(self):
        self._scroll_horizontally()
        item_rect = self.objectListView.GetItemRect(0, wx.LIST_RECT_BOUNDS)
        self.assertEqual(item_rect.x, -150)

        col2_left = item_rect.x + 300
        pt = wx.Point(col2_left + 8, _row_hit_test_y(item_rect))

        self.assertEqual(
            self.objectListView.HitTestSubItem(pt),
            (0, wx.LIST_HITTEST_ONITEMICON, 2),
        )

    def testGetSubItemRectWhenScrolledHorizontally(self):
        self._scroll_horizontally()
        item_rect = self.objectListView.GetItemRect(0, wx.LIST_RECT_BOUNDS)
        self.assertEqual(item_rect.x, -150)

        actual = self.objectListView.GetSubItemRect(0, 2, wx.LIST_RECT_BOUNDS)
        self.assertEqual(actual[0], item_rect.x + 300)


class NullableItem:

    def __init__(self, name, score=None, group=None):
        self.name = name
        self.score = score
        self.group = group


class TestFastObjectListViewSorting(wtc.WidgetTestCase):

    def setUp(self):
        super(TestFastObjectListViewSorting, self).setUp()

        panel = wx.Panel(self.frame, -1)
        self.objectListView = FastObjectListView(
            panel, -1, style=wx.LC_REPORT | wx.SUNKEN_BORDER
        )
        sizerPanel = wx.BoxSizer(wx.VERTICAL)
        sizerPanel.Add(self.objectListView, 1, wx.ALL | wx.EXPAND, 4)
        panel.SetSizer(sizerPanel)

        sizerFrame = wx.BoxSizer(wx.VERTICAL)
        sizerFrame.Add(panel, 1, wx.ALL | wx.EXPAND, 4)
        self.frame.SetSizer(sizerFrame)

        loadOLV(self.objectListView)
        self.frame.SetSize(wx.Size(600, 400))
        self.frame.Layout()

    def testSortWhileFiltered(self):
        self.objectListView.SetFilter(
            Filter.Predicate(lambda p: p.sex == "Female")
        )
        self.objectListView.RepopulateList()
        cindy = next(p for p in persons if p.name == "Cindy Dawn")
        self.objectListView.SelectObject(cindy)

        self.objectListView.SortBy(0, ascending=False)
        descending = [
            self.objectListView.GetObjectAt(i).name
            for i in range(self.objectListView.GetItemCount())
        ]
        self.assertEqual(
            descending, ["Zoe Meliko", "Ginger Hawk", "Cindy Dawn"]
        )
        self.assertEqual(self.objectListView.GetSelectedObject(), cindy)

        self.objectListView.SortBy(0, ascending=True)
        ascending = [
            self.objectListView.GetObjectAt(i).name
            for i in range(self.objectListView.GetItemCount())
        ]
        self.assertEqual(
            ascending, ["Cindy Dawn", "Ginger Hawk", "Zoe Meliko"]
        )
        self.assertEqual(self.objectListView.GetSelectedObject(), cindy)

    def testSortWithHeadFilterUpdatesVisibleItems(self):
        self.objectListView.SetFilter(Filter.Head(2))
        self.objectListView.RepopulateList()

        self.objectListView.SortBy(0, ascending=False)
        names = [
            self.objectListView.GetObjectAt(i).name
            for i in range(self.objectListView.GetItemCount())
        ]
        self.assertEqual(names, ["Zoe Meliko", "Ian Janide"])

    def testSortInvalidatesGetObjectAtCacheBeforeSelection(self):
        items = [NullableItem("Alpha"), NullableItem("Beta")]
        self.objectListView.SetColumns(
            [ColumnDefn("Name", "left", 120, "name")]
        )
        self.objectListView.SetObjects(items)
        self.objectListView.SortBy(0, ascending=True)
        self.objectListView.SelectObjects(items)

        seen = []

        def onSelected(evt):
            seen.append(
                (evt.GetIndex(), self.objectListView.GetObjectAt(evt.GetIndex()).name)
            )
            evt.Skip()

        self.objectListView.Bind(wx.EVT_LIST_ITEM_SELECTED, onSelected)
        self.objectListView.SortBy(0, ascending=False)

        self.assertIn((1, "Alpha"), seen)

    def testSortUpdatesItemCountWhenFilterLengthChanges(self):
        import itertools

        self.objectListView.SetFilter(
            lambda objs: list(itertools.takewhile(lambda p: p.name.lower() < "g", objs))
        )
        self.objectListView.SortBy(0, ascending=True)
        self.objectListView.RepopulateList()
        self.assertGreater(self.objectListView.GetItemCount(), 0)

        self.objectListView.SortBy(0, ascending=False)
        self.assertEqual(self.objectListView.GetItemCount(), 0)
        self.assertEqual(self.objectListView.GetFilteredObjects(), [])

    def testSortObjectsWithNoneStrings(self):
        self.objectListView.SetColumns(
            [ColumnDefn("Name", "left", 120, "name")]
        )
        self.objectListView.SetObjects(
            [
                NullableItem("b"),
                NullableItem(None),
                NullableItem("A"),
                NullableItem(None),
            ]
        )

        self.objectListView.SortBy(0, ascending=True)
        self.assertEqual(
            [
                self.objectListView.GetObjectAt(i).name
                for i in range(self.objectListView.GetItemCount())
            ],
            [None, None, "A", "b"],
        )

        self.objectListView.SortBy(0, ascending=False)
        self.assertEqual(
            [
                self.objectListView.GetObjectAt(i).name
                for i in range(self.objectListView.GetItemCount())
            ],
            ["b", "A", None, None],
        )

    def testSortObjectsWithNoneNumbers(self):
        self.objectListView.SetColumns(
            [
                ColumnDefn("Score", "right", 80, "score"),
                ColumnDefn("Name", "left", 120, "name"),
            ]
        )
        self.objectListView.SetObjects(
            [
                NullableItem("b", 10),
                NullableItem(None, None),
                NullableItem("c", 2),
            ]
        )

        self.objectListView.SortBy(0, ascending=True)
        self.assertEqual(
            [
                self.objectListView.GetObjectAt(i).score
                for i in range(self.objectListView.GetItemCount())
            ],
            [None, 2, 10],
        )

        self.objectListView.SortBy(0, ascending=False)
        self.assertEqual(
            [
                self.objectListView.GetObjectAt(i).score
                for i in range(self.objectListView.GetItemCount())
            ],
            [10, 2, None],
        )

    def testUpdateColumnSortIndicatorsRepaints(self):
        header = next(
            (
                child
                for child in self.objectListView.GetChildren()
                if child.GetName() == "wxlistctrlcolumntitles"
            ),
            None,
        )
        if header is None:
            self.skipTest("Platform uses a native non-wx header control")

        painted = False

        def onPaint(evt):
            nonlocal painted
            painted = True
            evt.Skip()

        def waitForPaint():
            deadline = time.monotonic() + 1
            while not painted and time.monotonic() < deadline:
                wx.Yield()
                if not painted:
                    wx.MilliSleep(5)
            self.assertTrue(painted, "Timed out waiting for a header paint")

        self.objectListView.SortBy(0, ascending=True)
        ascendingImage = self.objectListView.GetColumn(0).GetImage()
        self.assertNotEqual(ascendingImage, -1)
        header.Bind(wx.EVT_PAINT, onPaint)
        header.Refresh()
        waitForPaint()
        wx.Yield()

        painted = False
        self.objectListView.SortBy(0, ascending=False)
        descendingImage = self.objectListView.GetColumn(0).GetImage()
        self.assertNotEqual(descendingImage, -1)
        self.assertNotEqual(descendingImage, ascendingImage)
        waitForPaint()

    @contextlib.contextmanager
    def captureColumnImages(self):
        updates = []
        original = self.objectListView.SetColumnImage

        def record(col, image):
            updates.append((col, image))
            return original(col, image)

        with unittest.mock.patch.object(
            self.objectListView, "SetColumnImage", side_effect=record
        ):
            yield updates

    def testSetSortColumnClearsPreviousIndicatorWithoutResorting(self):
        upImage = self.objectListView.smallImageList.GetImageIndex(
            ObjectListView.NAME_UP_IMAGE
        )
        self.objectListView.SortBy(0, ascending=True)

        with self.captureColumnImages() as updates:
            self.objectListView.SetSortColumn(1, resortNow=False)

        self.assertEqual(updates, [(0, -1), (1, upImage)])

    def testSetSortColumnClearsPreviousIndicatorWhenResorting(self):
        upImage = self.objectListView.smallImageList.GetImageIndex(
            ObjectListView.NAME_UP_IMAGE
        )
        self.objectListView.SortBy(0, ascending=True)

        with self.captureColumnImages() as updates:
            self.objectListView.SetSortColumn(1, resortNow=True)

        self.assertEqual(updates, [(0, -1), (1, upImage)])

    def testClearingSortColumnRemovesIndicator(self):
        self.objectListView.SortBy(0, ascending=True)

        with self.captureColumnImages() as updates:
            self.objectListView.SetSortColumn(None, resortNow=False)

        self.assertEqual(updates, [(0, -1)])


class TestGroupListViewNoneKeys(wtc.WidgetTestCase):

    def setUp(self):
        super(TestGroupListViewNoneKeys, self).setUp()

        panel = wx.Panel(self.frame, -1)
        self.objectListView = GroupListView(
            panel, -1, style=wx.LC_REPORT | wx.SUNKEN_BORDER, useExpansionColumn=False
        )
        sizerPanel = wx.BoxSizer(wx.VERTICAL)
        sizerPanel.Add(self.objectListView, 1, wx.ALL | wx.EXPAND, 4)
        panel.SetSizer(sizerPanel)

        sizerFrame = wx.BoxSizer(wx.VERTICAL)
        sizerFrame.Add(panel, 1, wx.ALL | wx.EXPAND, 4)
        self.frame.SetSizer(sizerFrame)

    def testSortGroupsWithNoneKey(self):
        self.objectListView.SetColumns(
            [ColumnDefn("Group", "left", 100, "group")]
        )
        self.objectListView.SetObjects(
            [
                NullableItem("b", group="Beta"),
                NullableItem("x", group=None),
                NullableItem("a", group="Alpha"),
            ]
        )

        self.objectListView.SortBy(0, ascending=True)
        self.assertEqual(
            [g.key for g in self.objectListView.groups],
            [None, "Alpha", "Beta"],
        )

        self.objectListView.SortBy(0, ascending=False)
        self.assertEqual(
            [g.key for g in self.objectListView.groups],
            ["Beta", "Alpha", None],
        )

    def testSortWithinGroupWithNoneSecondaryKey(self):
        self.objectListView.SetColumns(
            [
                ColumnDefn("Name", "left", 120, "name"),
                ColumnDefn("Group", "left", 100, "group"),
                ColumnDefn("Score", "right", 80, "score"),
            ]
        )
        self.objectListView.SetAlwaysGroupByColumn(1)
        self.objectListView.SetObjects(
            [
                NullableItem("a", score=2, group="Beta"),
                NullableItem("b", score=1, group="Beta"),
                NullableItem(None, score=1, group="Beta"),
            ]
        )

        self.objectListView.SortBy(2, ascending=True)
        self.assertEqual(
            [obj.name for obj in self.objectListView.GetFilteredObjects()],
            [None, "b", "a"],
        )

    def testSortWithinGroupWithNonePrimaryAndSecondaryKeys(self):
        self.objectListView.SetColumns(
            [
                ColumnDefn("Name", "left", 120, "name"),
                ColumnDefn("Group", "left", 100, "group"),
                ColumnDefn("Score", "right", 80, "score"),
            ]
        )
        self.objectListView.SetAlwaysGroupByColumn(1)
        self.objectListView.SetObjects(
            [
                NullableItem("b", score=None, group="Beta"),
                NullableItem("a", score=1, group="Beta"),
                NullableItem(None, score=None, group="Beta"),
                NullableItem(None, score=1, group="Beta"),
                NullableItem("A", score=None, group="Beta"),
            ]
        )

        self.objectListView.SortBy(2, ascending=True)
        self.assertEqual(
            [
                (obj.score, obj.name)
                for obj in self.objectListView.GetFilteredObjects()
            ],
            [(None, None), (None, "A"), (None, "b"), (1, None), (1, "a")],
        )

        self.objectListView.SortBy(2, ascending=False)
        self.assertEqual(
            [
                (obj.score, obj.name)
                for obj in self.objectListView.GetFilteredObjects()
            ],
            [(1, "a"), (1, None), (None, "b"), (None, "A"), (None, None)],
        )


class TestObjectListViewSorting(wtc.WidgetTestCase):

    def setUp(self):
        super().setUp()
        self.table = ObjectListView(
            self.frame, style=wx.LC_REPORT | wx.SUNKEN_BORDER
        )
        layout = wx.BoxSizer(wx.VERTICAL)
        layout.Add(self.table, 1, wx.EXPAND)
        self.frame.SetSizer(layout)
        self.frame.SetSize(wx.Size(400, 300))
        self.frame.Layout()

    def testSortObjectsWithNoneStrings(self):
        self.table.SetColumns([ColumnDefn("Name", "left", 120, "name")])
        self.table.SetObjects(
            [
                NullableItem("z"),
                NullableItem(None),
                NullableItem("A"),
                NullableItem(None),
            ]
        )

        self.table.SortBy(0, ascending=True)
        self.assertEqual(
            [self.table.GetObjectAt(i).name for i in range(self.table.GetItemCount())],
            [None, None, "A", "z"],
        )

        self.table.SortBy(0, ascending=False)
        self.assertEqual(
            [self.table.GetObjectAt(i).name for i in range(self.table.GetItemCount())],
            ["z", "A", None, None],
        )

    def testSortObjectsWithNoneAndMixedNumbers(self):
        self.table.SetColumns(
            [
                ColumnDefn("Score", "right", 80, "score"),
                ColumnDefn("Name", "left", 120, "name"),
            ]
        )
        self.table.SetObjects(
            [
                NullableItem("a", 10.0),
                NullableItem("b", None),
                NullableItem("c", 2),
                NullableItem("d", 2.5),
            ]
        )

        self.table.SortBy(0, ascending=True)
        self.assertEqual(
            [self.table.GetObjectAt(i).score for i in range(self.table.GetItemCount())],
            [None, 2, 2.5, 10.0],
        )

        self.table.SortBy(0, ascending=False)
        self.assertEqual(
            [self.table.GetObjectAt(i).score for i in range(self.table.GetItemCount())],
            [10.0, 2.5, 2, None],
        )


if __name__ == '__main__':
    unittest.main()
