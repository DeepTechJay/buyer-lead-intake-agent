const fs = require("fs");
const {
  Document, Packer, Paragraph, TextRun, HeadingLevel, AlignmentType,
  Header, Footer, PageNumber, LevelFormat, convertInchesToTwip,
} = require("docx");

const md = fs.readFileSync(__dirname + "/../WRITEUP.md", "utf8");
const lines = md.split("\n");

// --- inline **bold** parser -> TextRun[] -------------------------------
function parseInline(text) {
  const runs = [];
  const re = /\*\*(.+?)\*\*/g;
  let last = 0, m;
  while ((m = re.exec(text)) !== null) {
    if (m.index > last) runs.push(new TextRun({ text: text.slice(last, m.index), size: 21 }));
    runs.push(new TextRun({ text: m[1], bold: true, size: 21 }));
    last = re.lastIndex;
  }
  if (last < text.length) runs.push(new TextRun({ text: text.slice(last), size: 21 }));
  return runs.length ? runs : [new TextRun({ text, size: 21 })];
}

const children = [];

// Title block
children.push(new Paragraph({
  text: "Buyer Lead Intake Agent",
  heading: HeadingLevel.TITLE,
  alignment: AlignmentType.LEFT,
  spacing: { after: 60 },
}));
children.push(new Paragraph({
  children: [new TextRun({ text: "Written Explanation — AgentMira Engineering Case Study", italics: true, size: 24, color: "555555" })],
  spacing: { after: 300 },
}));

let i = 0;
// skip the markdown's own H1 line (we already rendered a title block)
if (lines[0] && lines[0].startsWith("# ")) i = 1;

let listBuffer = null;
function flushList() {
  if (listBuffer && listBuffer.length) {
    for (const item of listBuffer) {
      children.push(new Paragraph({
        children: parseInline(item),
        bullet: { level: 0 },
        spacing: { after: 50 },
      }));
    }
  }
  listBuffer = null;
}

let paraBuffer = [];
function flushPara() {
  if (paraBuffer.length) {
    const text = paraBuffer.join(" ").trim();
    if (text) {
      children.push(new Paragraph({
        children: parseInline(text),
        spacing: { after: 140 },
        alignment: AlignmentType.JUSTIFIED,
      }));
    }
    paraBuffer = [];
  }
}

for (; i < lines.length; i++) {
  const line = lines[i];

  if (line.startsWith("## ")) {
    flushPara(); flushList();
    children.push(new Paragraph({
      text: line.slice(3).trim(),
      heading: HeadingLevel.HEADING_1,
      spacing: { before: 200, after: 100 },
    }));
    continue;
  }
  if (line.startsWith("### ")) {
    flushPara(); flushList();
    children.push(new Paragraph({
      children: parseInline(line.slice(4).trim()),
      heading: HeadingLevel.HEADING_2,
      spacing: { before: 160, after: 70 },
    }));
    continue;
  }
  if (/^- /.test(line)) {
    flushPara();
    if (!listBuffer) listBuffer = [];
    listBuffer.push(line.slice(2).trim());
    continue;
  }
  if (line.trim() === "") {
    flushPara();
    flushList();
    continue;
  }
  // continuation of a numbered-ish or plain paragraph line
  flushList();
  paraBuffer.push(line.trim());
}
flushPara();
flushList();

const doc = new Document({
  styles: {
    default: {
      document: { run: { font: "Calibri", size: 22 } },
    },
    paragraphStyles: [
      {
        id: "Title", name: "Title", basedOn: "Normal", next: "Normal",
        run: { size: 40, bold: true, color: "1A1A1A", font: "Calibri" },
      },
      {
        id: "Heading1", name: "Heading 1", basedOn: "Normal", next: "Normal",
        run: { size: 25, bold: true, color: "1F4E5F", font: "Calibri" },
        paragraph: { border: { bottom: { color: "1F4E5F", space: 4, style: "single", size: 6 } } },
      },
      {
        id: "Heading2", name: "Heading 2", basedOn: "Normal", next: "Normal",
        run: { size: 21, bold: true, color: "2E6E82", font: "Calibri" },
      },
    ],
  },
  sections: [
    {
      properties: {
        page: {
          size: { width: 12240, height: 15840 }, // US Letter
          margin: { top: convertInchesToTwip(0.75), bottom: convertInchesToTwip(0.75), left: convertInchesToTwip(0.9), right: convertInchesToTwip(0.9) },
        },
      },
      headers: {
        default: new Header({
          children: [new Paragraph({
            alignment: AlignmentType.RIGHT,
            children: [new TextRun({ text: "AgentMira Case Study — Buyer Lead Intake Agent", size: 16, color: "888888" })],
          })],
        }),
      },
      footers: {
        default: new Footer({
          children: [new Paragraph({
            alignment: AlignmentType.CENTER,
            children: [new TextRun({ children: [PageNumber.CURRENT], size: 18, color: "888888" })],
          })],
        }),
      },
      children,
    },
  ],
});

Packer.toBuffer(doc).then((buf) => {
  fs.writeFileSync(__dirname + "/WRITEUP.docx", buf);
  console.log("wrote WRITEUP.docx");
});
