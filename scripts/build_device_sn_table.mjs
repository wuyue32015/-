import fs from "node:fs/promises";
import { SpreadsheetFile, Workbook } from "@oai/artifact-tool";

const outputDir = "outputs/device_table";
const outputPath = `${outputDir}/设备通道序列号表.xlsx`;

const rows = [
  ["COD02", "CH2", "00821-000158A-1BEF00106"],
  ["COD02", "CH3", "00821-000158A-1BEF00113"],
  ["COD02", "CH4", "00821-000158A-1BEF00355"],
  ["COD02", "CH5", "00821-000158A-1BEF00037"],
  ["COD03", "CH2", "00821-000158A-1BEK00438"],
  ["COD03", "CH3", "00821-000158A-1BEK00445"],
  ["COD03", "CH4", "00821-000158A-1BEK00408"],
  ["COD03", "CH5", "00821-000158A-1BEF00356"],
  ["COD04", "CH2", "00821-000158A-1BEK00452"],
  ["COD04", "CH3", "00821-000158A-1314690"],
  ["COD04", "CH4", "00821-000158A-1BEK00442"],
  ["COD04", "CH5", "00821-000158A-1BEJ00246"],
];

const workbook = Workbook.create();
const sheet = workbook.worksheets.getOrAdd("设备SN表", {
  renameFirstIfOnlyNewSpreadsheet: true,
});

sheet.showGridLines = false;
sheet.getRange("A1:C1").values = [["设备通道序列号表", null, null]];
sheet.mergeCells("A1:C1");
sheet.getRange("A1:C1").format = {
  fill: "#1F4E79",
  font: { bold: true, color: "#FFFFFF" },
};

sheet.getRange("A3:C3").values = [["设备编号", "通道号", "序列号（SN）"]];
sheet.getRange("A4:C15").values = rows;

sheet.getRange("A3:C15").format = {
  verticalAlignment: "center",
};
sheet.getRange("A3:C3").format = {
  fill: "#D9EAF7",
  font: { bold: true, color: "#17365D" },
};
sheet.getRange("A4:B15").format.horizontalAlignment = "center";
sheet.getRange("C4:C15").format.numberFormat = "@";
sheet.getRange("C4:C15").format.horizontalAlignment = "left";
sheet.getRange("A3:C15").format.wrapText = false;

sheet.getRange("A:A").format.columnWidthPx = 100;
sheet.getRange("B:B").format.columnWidthPx = 90;
sheet.getRange("C:C").format.columnWidthPx = 270;

const table = sheet.tables.add("A3:C15", true, "DeviceSNTable");
table.showFilterButton = true;

sheet.freezePanes.freezeRows(3);

const check = await workbook.inspect({
  kind: "table",
  range: "设备SN表!A1:C15",
  include: "values",
  tableMaxRows: 20,
  tableMaxCols: 3,
});
console.log(check.ndjson);

const errors = await workbook.inspect({
  kind: "match",
  searchTerm: "#REF!|#DIV/0!|#VALUE!|#NAME\\?|#N/A",
  options: { useRegex: true, maxResults: 100 },
  summary: "final formula error scan",
});
console.log(errors.ndjson);

await fs.mkdir(outputDir, { recursive: true });
const output = await SpreadsheetFile.exportXlsx(workbook);
await output.save(outputPath);

try {
  const preview = await workbook.render({
    sheetName: "设备SN表",
    autoCrop: "all",
    scale: 1,
    format: "png",
  });
  const previewBytes = new Uint8Array(await preview.arrayBuffer());
  await fs.writeFile(`${outputDir}/设备通道序列号表_预览.png`, previewBytes);
  console.log(`${outputDir}/设备通道序列号表_预览.png`);
} catch (error) {
  console.log(`Preview render skipped: ${error.message}`);
}

console.log(outputPath);
