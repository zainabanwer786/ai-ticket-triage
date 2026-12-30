Attribute VB_Name = "BusPlannerButton"
Option Explicit

' Runs the Python pipeline, then loads the new results into this dashboard.
Sub RunPipeline()
    Dim folder As String, pythonExe As String, wsh As Object
    Dim exitCode As Long, wb As Workbook

    folder = ThisWorkbook.Path
    If Dir(folder & "\run_pipeline.py") = "" Then
        MsgBox "Save this workbook in the same folder as run_pipeline.py, then try again.", vbExclamation
        Exit Sub
    End If
    For Each wb In Workbooks
        If LCase(wb.Name) = "tickets_clean.xlsx" Then
            MsgBox "Please close tickets_clean.xlsx, then click the button again.", vbExclamation
            Exit Sub
        End If
    Next wb

    pythonExe = "python"
    If Dir(folder & "\.venv\Scripts\python.exe") <> "" Then pythonExe = ".venv\Scripts\python.exe"

    ' Start the scripts and wait. On an error the black window stays open so it can be read.
    Set wsh = CreateObject("WScript.Shell")
    wsh.CurrentDirectory = folder
    exitCode = wsh.Run("cmd /c """ & pythonExe & " run_pipeline.py || (pause & exit 1)""", 1, True)
    If exitCode <> 0 Then
        MsgBox "The pipeline stopped, so the dashboard was not changed.", vbExclamation
        Exit Sub
    End If

    UpdateDashboard
End Sub

' Loads the latest results into the dashboard. Free: it does not run the scripts or use Claude.
Sub UpdateDashboard()
    LoadTickets ThisWorkbook.Path & "\tickets_clean.xlsx"
    LoadAccuracy ThisWorkbook.Path & "\accuracy_summary.txt"
    RepairHeadlines
    RefreshDashboard
    HighlightHighestBar "Late first replies by topic"
    HighlightHighestBar "Tickets by day"
    MsgBox "Done. The dashboard shows the latest week, and the Accuracy sheet shows Claude's score.", vbInformation
End Sub

' Puts the new clean tickets into the Tickets table.
Private Sub LoadTickets(filePath As String)
    Dim xl As Object, src As Object, used As Object
    Dim headers As Variant, body As Variant, nRows As Long, nCols As Long
    Dim ws As Worksheet, tbl As ListObject

    ' Read the file in a separate, hidden Excel, so it cannot affect this workbook
    Set xl = CreateObject("Excel.Application")
    Set src = xl.Workbooks.Open(filePath, 0, True)
    Set used = src.Worksheets("Tickets").UsedRange
    nRows = used.Rows.Count - 1
    nCols = used.Columns.Count
    headers = used.Rows(1).Value
    body = used.Offset(1, 0).Resize(nRows, nCols).Value
    Set used = Nothing
    src.Close False
    Set src = Nothing
    xl.Quit
    Set xl = Nothing

    Set ws = ThisWorkbook.Worksheets("Tickets")
    If ws.ListObjects.Count = 0 Then
        ' The table is missing: build it again
        ws.Cells.ClearContents
        ws.Range("A1").Resize(1, nCols).Value = headers
        ws.Range("A2").Resize(nRows, nCols).Value = body
        Set tbl = ws.ListObjects.Add(xlSrcRange, ws.Range("A1").Resize(nRows + 1, nCols), , xlYes)
    Else
        Set tbl = ws.ListObjects(1)
        If tbl.ListRows.Count <> nRows Then
            If Not tbl.DataBodyRange Is Nothing Then tbl.DataBodyRange.ClearContents
            tbl.Resize tbl.Range.Cells(1, 1).Resize(nRows + 1, nCols)
        End If
        tbl.DataBodyRange.Value = body
    End If
    If tbl.Name <> "Tickets" Then tbl.Name = "Tickets"
End Sub

' Writes the four headline formulas again if they show an error.
Private Sub RepairHeadlines()
    RepairOne "Total tickets", "=ROWS(Tickets[ticket_id])"
    RepairOne "Urgent tickets", "=COUNTIF(Tickets[ai_urgency],""High"")"
    RepairOne "Late replies", "=AVERAGE(Tickets[sla_breached])"
    RepairOne "Avg rating", "=AVERAGE(Tickets[csat])"
End Sub

Private Sub RepairOne(label As String, headlineFormula As String)
    Dim found As Range, target As Range
    With ThisWorkbook.Worksheets("Dashboard")
        Set found = .Rows(3).Find(What:=label, LookIn:=xlValues, LookAt:=xlPart)
        If found Is Nothing Then Exit Sub
        Set target = .Cells(4, found.Column)
        If IsError(target.Value) Then target.Formula = headlineFormula
    End With
End Sub

' Copies the accuracy report into a sheet called Accuracy.
Private Sub LoadAccuracy(filePath As String)
    Dim ws As Worksheet, textLine As String, fileNo As Integer, r As Long
    On Error Resume Next
    Set ws = ThisWorkbook.Worksheets("Accuracy")
    On Error GoTo 0
    If ws Is Nothing Then
        Set ws = ThisWorkbook.Worksheets.Add(After:=ThisWorkbook.Worksheets(ThisWorkbook.Worksheets.Count))
        ws.Name = "Accuracy"
    End If
    ws.Cells.Clear
    ws.Columns(1).NumberFormat = "@"
    ws.Columns(1).Font.Name = "Consolas"
    ws.Cells(1, 1).Value = "Last run: " & Format(Now, "yyyy-mm-dd hh:nn")

    r = 3
    fileNo = FreeFile
    Open filePath For Input As #fileNo
    Do While Not EOF(fileNo)
        Line Input #fileNo, textLine
        ws.Cells(r, 1).Value = textLine
        r = r + 1
    Loop
    Close #fileNo
End Sub

Private Sub RefreshDashboard()
    Dim ws As Worksheet, pt As PivotTable
    For Each ws In ThisWorkbook.Worksheets
        For Each pt In ws.PivotTables
            pt.HasAutoFormat = False   ' keep the column widths
            pt.PivotCache.Refresh
        Next pt
    Next ws
    ThisWorkbook.Worksheets("Dashboard").Activate
End Sub

' Colors the highest bar orange and the others grey in the chart with this title.
Private Sub HighlightHighestBar(chartTitleText As String)
    Dim co As ChartObject, barValues As Variant, i As Long, highest As Long
    On Error GoTo SkipColors   ' a color problem must never stop the report
    For Each co In ThisWorkbook.Worksheets("Dashboard").ChartObjects
        If co.Chart.HasTitle Then
            If LCase(Trim(co.Chart.ChartTitle.Text)) = LCase(chartTitleText) Then
                With co.Chart.SeriesCollection(1)
                    barValues = .Values
                    highest = LBound(barValues)
                    For i = LBound(barValues) To UBound(barValues)
                        If barValues(i) > barValues(highest) Then highest = i
                    Next i
                    For i = LBound(barValues) To UBound(barValues)
                        .Points(i - LBound(barValues) + 1).Format.Fill.ForeColor.RGB = _
                            IIf(i = highest, RGB(228, 108, 10), RGB(95, 95, 95))
                    Next i
                End With
            End If
        End If
    Next co
SkipColors:
End Sub
