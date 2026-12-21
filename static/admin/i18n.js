// Amharic for the staff page. Texts are looked up by their English wording, so a
// missing one simply stays English. h() in ui.js translates every text it shows.

let lang = "en";
try { lang = localStorage.getItem("lang") === "am" ? "am" : "en"; } catch { /* private mode */ }

export const language = () => lang;
export function setLanguage(value) {
  lang = value;
  try { localStorage.setItem("lang", value); } catch { /* */ }
}
export const tr = (text) => (lang === "am" && typeof text === "string" ? AM[text] ?? text : text);

export const MONTHS_AM = ["መስከረም", "ጥቅምት", "ኅዳር", "ታኅሣሥ", "ጥር", "የካቲት", "መጋቢት", "ሚያዝያ", "ግንቦት", "ሰኔ", "ሐምሌ", "ነሐሴ", "ጳጉሜን"];

const AM = {
  // Menu and common
  "Overview": "አጠቃላይ እይታ", "Class work": "የክፍል ሥራ", "Question bank": "የጥያቄ ባንክ", "Students": "ተማሪዎች", "Insights": "ትንታኔ",
  "Marks": "ውጤቶች", "System": "ሲስተም", "Exports and data": "መረጃ ማውጫ", "Classes & subjects": "ክፍሎችና የትምህርት ዓይነቶች", "Staff": "ሠራተኞች",
  "Academic years": "የትምህርት ዘመናት", "School settings": "የትምህርት ቤት ቅንብሮች", "Activity log": "የእንቅስቃሴ መዝገብ", "Live class": "የቀጥታ ክፍል",
  "Loading…": "በመጫን ላይ…", "Sign in": "ግባ", "Sign out": "ውጣ", "Save": "አስቀምጥ", "Cancel": "ሰርዝ", "Yes": "አዎ", "Edit": "አስተካክል",
  "Add": "ጨምር", "Print": "አትም", "Download": "አውርድ", "Import": "አስገባ", "Show": "አሳይ", "Done": "ተጠናቋል", "Saved": "ተቀምጧል", "None.": "የለም።",
  "Username": "የተጠቃሚ ስም", "Password": "የይለፍ ቃል", "Full name": "ሙሉ ስም", "Name": "ስም", "No.": "ተ.ቁ", "Sex": "ጾታ", "Female": "ሴት", "Male": "ወንድ",
  "Phone": "ስልክ", "Class": "ክፍል", "Grade": "ክፍል ደረጃ", "Section": "ንዑስ ርዕስ", "Unit": "ምዕራፍ", "Subject": "የትምህርት ዓይነት", "Term": "ሴሚስተር",
  "Period": "ጊዜ", "All time": "ሁሉም ጊዜ", "Choose days": "ቀናት ምረጥ", "From": "ከ", "To": "እስከ", "Day": "ቀን", "Month": "ወር",
  "Semester 1": "1ኛ ሴሚስተር", "Semester 2": "2ኛ ሴሚስተር", "Today": "ዛሬ", "Yesterday": "ትናንት", "Never": "በጭራሽ",
  // Overview
  "Getting started": "ለመጀመር", "Create the academic year": "የትምህርት ዘመኑን ይፍጠሩ", "Add subjects (e.g. Mathematics)": "የትምህርት ዓይነቶችን ይጨምሩ (ለምሳሌ ሒሳብ)",
  "Create classes (e.g. 7A, 8B)": "ክፍሎችን ይፍጠሩ (ለምሳሌ 7A፣ 8B)", "Add teachers and assign their classes": "መምህራንን ይጨምሩና ክፍሎቻቸውን ይመድቡ",
  "Import each class list": "የእያንዳንዱን ክፍል ስም ዝርዝር ያስገቡ", "Classes this year": "የዘንድሮ ክፍሎች", "Your classes": "የእርስዎ ክፍሎች",
  "No academic year yet": "ገና የትምህርት ዘመን የለም", "By class": "በክፍል", "By unit": "በምዕራፍ", "Teachers": "መምህራን",
  "Active students": "የተሳተፉ ተማሪዎች", "Questions": "ጥያቄዎች", "Quizzes": "ፈተናዎች", "Average": "አማካይ", "Quiz average": "የፈተና አማካይ", "Work set": "የተሰጠ ሥራ", "Last used": "መጨረሻ ጥቅም ላይ የዋለው",
  "Marks entered": "የገቡ ውጤቶች", "Bank questions": "የባንክ ጥያቄዎች", "Last sign-in": "መጨረሻ የገባበት", "Teacher": "መምህር", "Right answers": "ትክክለኛ መልሶች", "Answers": "መልሶች",
  // Students and cards
  "Guardian": "አሳዳጊ", "Guardian phone": "የአሳዳጊ ስልክ", "PIN card": "የፒን ካርድ", "Issued": "ተሰጥቷል", "Move": "አዛውር", "Left": "ለቋል", "Report": "ዘገባ",
  "New PIN": "አዲስ ፒን", "Print sign-in cards": "የመግቢያ ካርዶችን አትም", "Import a class list": "የክፍል ስም ዝርዝር አስገባ", "New class": "አዲስ ክፍል",
  "Mark as left": "ለቋል ብለህ መዝግብ", "Make cards": "ካርዶችን አዘጋጅ", "Make new cards": "አዲስ ካርዶች አዘጋጅ", "← Students": "← ተማሪዎች",
  "Delete all data": "ሁሉንም መረጃ ሰርዝ", "Students who left": "የለቀቁ ተማሪዎች", "Address in the QR code": "በQR ኮድ ውስጥ ያለው አድራሻ",
  // Class work
  "Work set for the class": "ለክፍሉ የተሰጠ ሥራ", "Set new work": "አዲስ ሥራ ስጥ", "Set work": "ሥራ ስጥ", "Read a section": "ንዑስ ርዕስ አንብብ", "Practice quiz": "የልምምድ ፈተና", "Exercises": "መልመጃዎች",
  "Title": "ርዕስ", "Due (optional)": "የማስረከቢያ ቀን (አማራጭ)", "Note for students": "ለተማሪዎች ማስታወሻ", "Done with it": "ተጠናቋል", "Quiz": "ፈተና", "Read": "ንባብ",
  "Hidden": "የተደበቀ", "Open": "ክፍት", "Follow the school": "የትምህርት ቤቱን ተከተል", "Who has done the work": "ሥራውን የሠሩ", "Student": "ተማሪ",
  "Class activity by unit": "የክፍል እንቅስቃሴ በምዕራፍ", "Questions asked": "የተጠየቁ ጥያቄዎች", "Not in the book": "በመጽሐፉ የሌለ", "Exercises checked": "የታረሙ መልመጃዎች",
  // Question bank
  "To review": "ለመገምገም", "Approved": "የጸደቁ", "Rejected": "ያልጸደቁ", "Approve": "አጽድቅ", "Reject": "ውድቅ አድርግ", "Write questions": "ጥያቄዎችን ጻፍ",
  "Write questions with the AI": "በAI ጥያቄዎችን ጻፍ", "Write a question yourself": "ጥያቄ ራስዎ ይጻፉ", "Question": "ጥያቄ", "Add question": "ጥያቄ ጨምር",
  "Explanation (optional)": "ማብራሪያ (አማራጭ)", "Whole unit": "ሙሉ ምዕራፍ", "Options: tick the correct one": "አማራጮች፦ ትክክለኛውን ምረጥ",
  "Nothing waiting for review.": "የሚገመገም ጥያቄ የለም።", "None yet.": "ገና የለም።",
  // Insights
  "Needs attention": "ትኩረት የሚሹ", "Read by": "ያነበቡ", "Quiz answers right": "ትክክለኛ የፈተና መልሶች", "Exercises right": "ትክክለኛ መልመጃዎች", "Weak": "ደካማ",
  "Sections read": "የተነበቡ ንዑስ ርዕሶች", "Quizzes taken": "የተሠሩ ፈተናዎች", "Lab visits": "የላብ ጉብኝቶች", "Last active": "መጨረሻ የታየበት",
  "Working now": "አሁን እየሠሩ ያሉ", "Signed in today": "ዛሬ የገቡ", "Questions today": "የዛሬ ጥያቄዎች", "Quizzes today": "የዛሬ ፈተናዎች", "Exercises today": "የዛሬ መልመጃዎች",
  "Now": "አሁን", "Working": "እየሠራ ነው", "Was here today": "ዛሬ ነበር", "Not signed in": "አልገባም", "No activity in this period yet.": "በዚህ ጊዜ ምንም እንቅስቃሴ የለም።",
  // Marks
  "Submitted": "ቀርቧል", "Locked": "ተቆልፏል", "Submit marks": "ውጤት አቅርብ", "Submit": "አቅርብ", "Lock marks": "ውጤት ቆልፍ", "Lock": "ቆልፍ", "Reopen": "እንደገና ክፈት",
  "Assessment plan": "የምዘና ዕቅድ", "Make the plan": "ዕቅዱን አዘጋጅ", "Total": "ድምር", "out of 100": "ከ100", "Saving…": "በማስቀመጥ ላይ…", "All marks saved": "ሁሉም ውጤቶች ተቀምጠዋል",
  "Not saved": "አልተቀመጠም", "Use app quizzes": "የመተግበሪያውን ፈተናዎች ተጠቀም", "All subjects (results)": "ሁሉም ትምህርቶች (ውጤት)", "Assessment": "ምዘና", "Weight %": "ክብደት %",
  "Marked out of": "ከስንት ይታረማል", "+ Add another": "+ ሌላ ጨምር", "Import marks from Excel": "ውጤት ከExcel አስገባ", "Save marks": "ውጤት አስቀምጥ",
  "Classwork": "የክፍል ሥራ", "Mid-semester test": "የሴሚስተር አጋማሽ ፈተና", "Final exam": "የማጠቃለያ ፈተና",
  "Type a mark and press Enter for the next student. Arrow keys move between cells. Marks save by themselves.": "ውጤት ጽፈው ለቀጣዩ ተማሪ Enter ይጫኑ። ውጤቶች በራሳቸው ይቀመጣሉ።",
  // System
  "Everything works.": "ሁሉም ይሠራል።", "Working, with something to do.": "ይሠራል፣ ግን የሚደረግ ነገር አለ።", "Something needs attention.": "ትኩረት የሚሻ ነገር አለ።",
  "Study app": "የጥናት መተግበሪያ", "Textbooks": "መማሪያ መጻሕፍት", "AI model": "የAI ሞዴል", "Disk space": "የዲስክ ቦታ", "Daily backup": "ዕለታዊ መጠባበቂያ", "Copy on USB": "በUSB ላይ ያለ ቅጂ",
  "Running": "እየሠራ ነው", "Backups on this computer": "በዚህ ኮምፒውተር ያሉ መጠባበቂያዎች", "Back up now": "አሁን መጠባበቂያ ያዝ", "Copy to a USB stick": "ወደ USB ቅዳ",
  "Look for USB sticks": "USB ፈልግ", "No USB stick found.": "USB አልተገኘም።", "Copy": "ቅዳ", "Restore": "መልስ", "Restore a file from USB": "ከUSB ፋይል መልስ",
  "Daily": "ዕለታዊ", "Made by hand": "በእጅ የተሠራ", "Before a restore": "ከመመለስ በፊት", "Export": "አውጣ",
  // School, years, staff
  "Current": "የአሁኑ", "Make current": "የአሁኑ አድርግ", "New academic year": "አዲስ የትምህርት ዘመን", "Create year": "ዘመን ፍጠር", "First day": "የመጀመሪያ ቀን", "Last day": "የመጨረሻ ቀን",
  "Year (E.C.)": "ዓመት (ዓ.ም.)", "School name (English)": "የትምህርት ቤት ስም (እንግሊዝኛ)", "School name (Amharic)": "የትምህርት ቤት ስም (አማርኛ)", "Region": "ክልል",
  "Zone / sub-city": "ዞን / ክፍለ ከተማ", "Woreda": "ወረዳ", "Administrator": "አስተዳዳሪ", "Academic lead": "የትምህርት ኃላፊ", "Homeroom teacher": "የክፍል ኃላፊ መምህር",
  "Lab coordinator": "የላብ አስተባባሪ",
};
