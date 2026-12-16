from PyQt6.QtWidgets import QTableWidget
table = QTableWidget(5,2)
header = table.horizontalHeader()
print(dir(header))
