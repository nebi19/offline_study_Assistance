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
  "Give yourself your classes and subjects (Staff → your name)": "ክፍሎችዎንና የትምህርት ዓይነቶችዎን ለራስዎ ይመድቡ (ሠራተኞች → ስምዎ)",
  "Private tutor or study group": "የግል አስጠኚ ወይም የጥናት ቡድን", "A school": "ትምህርት ቤት", "A private tutor or study group": "የግል አስጠኚ ወይም የጥናት ቡድን", "Director, teachers and classes": "ርዕሰ መምህር፣ መምህራንና ክፍሎች", "One teacher with their own students": "አንድ መምህር ከራሱ ተማሪዎች ጋር", "Set up your tutoring": "የማስጠናት ሥራዎን ያዘጋጁ", "Your tutoring": "የእርስዎ ማስጠናት", "Name of your class or group (English)": "የክፍልዎ ወይም የቡድንዎ ስም (እንግሊዝኛ)", "Name (Amharic)": "ስም (አማርኛ)",
  "Students at risk": "ድጋፍ የሚያስፈልጋቸው ተማሪዎች", "All classes": "ሁሉም ክፍሎች", "Whole school": "መላው ትምህርት ቤት", "Why": "ምክንያት", "Practice": "ልምምድ",
  "Attendance": "መገኘት", "Register": "የስም ጥሪ", "Totals": "ድምር", "Save register": "የስም ጥሪውን አስቀምጥ", "Save changes": "ለውጦቹን አስቀምጥ", "Everyone present": "ሁሉም ተገኝተዋል", "Taken": "ተወስዷል", "Not taken yet": "ገና አልተወሰደም", "Go to today": "ወደ ዛሬ ሂድ", "Reason (optional)": "ምክንያት (ካለ)", "Missing a lot of school": "ብዙ ቀን የቀሩ", "This year so far": "ዘንድሮ እስካሁን", "Absent": "የቀረ", "Late": "ያረፈደ", "Excused": "በፈቃድ", "Missed": "የቀረባቸው", "Days": "ቀናት", "Mark": "ምልክት", "Reason": "ምክንያት", "Register saved": "የስም ጥሪው ተቀምጧል", "Register corrected": "የስም ጥሪው ተስተካክሏል",
  "Report cards": "የውጤት ካርዶች", "Print report cards": "የውጤት ካርዶችን አትም", "Back to marks": "ወደ ውጤቶች ተመለስ", "Term for conduct and remarks": "ለጠባይና አስተያየት የሚሆን ወሰነ ትምህርት", "Year average": "የዓመት አማካይ", "Year rank": "የዓመት ደረጃ", "Conduct": "ጠባይ", "Remark": "አስተያየት",
  "This week": "በዚህ ሳምንት", "Print weekly highlights": "የሳምንቱን ዋና ዋና ነጥቦች አትም", "Weekly highlights": "የሳምንቱ ዋና ዋና ነጥቦች", "Going well": "በጥሩ ሁኔታ ላይ ያሉ", "Worth a look": "ትኩረት የሚሹ", "Nothing yet this week.": "በዚህ ሳምንት እስካሁን ምንም የለም።", "same as last week": "ካለፈው ሳምንት ጋር እኩል", "Last week": "ያለፈው ሳምንት", "Streak (weeks)": "ተከታታይ ሳምንታት", "Badges": "ባጆች",
  "Overview": "አጠቃላይ እይታ", "Class work": "የክፍል ሥራ", "Question bank": "የጥያቄ ባንክ", "Live quiz": "የቀጥታ ውድድር", "Worksheets": "የሥራ ወረቀቶች", "Print": "አትም", "Badges & certificates": "ባጆችና የምስክር ወረቀቶች", "Print certificates": "የምስክር ወረቀቶችን አትም", "Live class quiz": "የክፍል የቀጥታ ውድድር", "Start the game": "ውድድሩን ጀምር", "Start": "ጀምር", "Next question": "ቀጣይ ጥያቄ", "See the winners": "አሸናፊዎችን እይ", "Show the answer now": "መልሱን አሁን አሳይ", "End the game": "ውድድሩን ጨርስ", "Full screen": "ሙሉ ማያ", "Top five": "ምርጥ አምስት", "The winners": "አሸናፊዎቹ", "New game": "አዲስ ውድድር", "Print the results": "ውጤቱን አትም", "Students": "ተማሪዎች", "Insights": "ትንታኔ",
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
  "Daily": "ዕለታዊ", "Made by hand": "በእጅ የተሠራ", "Before a restore": "ከመመለስ በፊት", "Before an update": "ከማሻሻያ በፊት", "Export": "አውጣ",
  // School, years, staff
  "Current": "የአሁኑ", "Make current": "የአሁኑ አድርግ", "New academic year": "አዲስ የትምህርት ዘመን", "Create year": "ዘመን ፍጠር", "First day": "የመጀመሪያ ቀን", "Last day": "የመጨረሻ ቀን",
  "Year (E.C.)": "ዓመት (ዓ.ም.)", "School name (English)": "የትምህርት ቤት ስም (እንግሊዝኛ)", "School name (Amharic)": "የትምህርት ቤት ስም (አማርኛ)", "Region": "ክልል",
  "Zone / sub-city": "ዞን / ክፍለ ከተማ", "Woreda": "ወረዳ", "Administrator": "አስተዳዳሪ", "Academic lead": "የትምህርት ኃላፊ", "Homeroom teacher": "የክፍል ኃላፊ መምህር",
  "Lab coordinator": "የላብ አስተባባሪ",
  // Tutoring groups
  "Tutoring groups": "የማጠናከሪያ ቡድኖች",
  "New group": "አዲስ ቡድን",
  "Your own groups for extra lessons, revision or students from outside the school.": "ለተጨማሪ ትምህርት፣ ለክለሳ ወይም ከትምህርት ቤቱ ውጪ ላሉ ተማሪዎች የራስዎ ቡድኖች።",
  "Tutoring groups are turned off at this school. The director can turn them on in School settings.": "በዚህ ትምህርት ቤት የማጠናከሪያ ቡድኖች ጠፍተዋል። ርዕሰ መምህሩ በትምህርት ቤት ቅንብሮች ሊያበሯቸው ይችላሉ።",
  "You have no groups yet. A group gets its own code that students type to join.": "እስካሁን ቡድን የለዎትም። እያንዳንዱ ቡድን ተማሪዎች ለመቀላቀል የሚጽፉት የራሱ ኮድ አለው።",
  "Code": "ኮድ",
  "How students join": "ተማሪዎች እንዴት ይቀላቀላሉ",
  "Students of this school open the student page, choose ": "የዚህ ትምህርት ቤት ተማሪዎች የተማሪውን ገጽ ከፍተው ",
  "Join a tutoring group": "የማጠናከሪያ ቡድን ተቀላቀል",
  ", type the code, then sign in with their own school card.": " ን ይመርጣሉ፣ ኮዱን ይጽፋሉ፣ ከዚያም በራሳቸው የትምህርት ቤት ካርድ ይገባሉ።",
  "For a student from outside the school, open the group and press ": "ከትምህርት ቤቱ ውጪ ላለ ተማሪ ቡድኑን ከፍተው ",
  "Add a student from outside": "ከውጪ ተማሪ ጨምር",
  ". Give them the PIN you are shown. They join with the same code.": " ን ይጫኑ። የሚታየዎትን ፒን ይስጧቸው። በዚያው ኮድ ይቀላቀላሉ።",
  "Set work and run live quizzes for a group from Class work and Live quiz, like for a class.": "ለቡድን ሥራ መስጠትና የቀጥታ ውድድር ማካሄድ ልክ እንደ ክፍል ከ«የክፍል ሥራ» እና «የቀጥታ ውድድር» ይቻላል።",
  "Students from the classes you teach cannot join your groups. The director can change this.": "የሚያስተምሯቸው ክፍሎች ተማሪዎች ቡድኖችዎን መቀላቀል አይችሉም። ርዕሰ መምህሩ ይህን ሊቀይሩት ይችላሉ።",
  "A group is yours alone. It is not part of marks, report cards or the school's lists.": "ቡድኑ የእርስዎ ብቻ ነው። የውጤት፣ የሪፖርት ካርድ ወይም የትምህርት ቤቱ ዝርዝሮች አካል አይደለም።",
  "New tutoring group": "አዲስ የማጠናከሪያ ቡድን",
  "The grade's units open for the group.": "የክፍል ደረጃው ምዕራፎች ለቡድኑ ይከፈታሉ።",
  "Create": "ፍጠር",
  "Join code": "የመቀላቀያ ኮድ",
  "New code": "አዲስ ኮድ",
  "Rename": "ስም ቀይር",
  "Rename group": "የቡድኑን ስም ቀይር",
  "Delete": "ሰርዝ",
  "Outside the school": "ከትምህርት ቤቱ ውጪ",
  "Remove": "አስወግድ",
  "No students yet. Give students of this school the code, or add a student from outside.": "እስካሁን ተማሪ የለም። ለዚህ ትምህርት ቤት ተማሪዎች ኮዱን ይስጡ፣ ወይም ከውጪ ተማሪ ይጨምሩ።",
  "← All groups": "← ሁሉም ቡድኖች",
  "Add a student from outside the school": "ከትምህርት ቤቱ ውጪ ተማሪ ጨምር",
  "Parent's phone (optional)": "የወላጅ ስልክ (አማራጭ)",
  "Only you see this student. Add them only with their family's agreement.": "ይህን ተማሪ የሚያዩት እርስዎ ብቻ ነዎት። የቤተሰባቸው ፈቃድ ሲኖር ብቻ ይጨምሯቸው።",
  "Sign-in card": "የመግቢያ ካርድ",
  "This PIN is shown only now. Print the card or write it down.": "ይህ ፒን የሚታየው አሁን ብቻ ነው። ካርዱን ያትሙ ወይም ይጻፉት።",
  "Student page → Join a tutoring group → type the code → choose your name → type the PIN.": "የተማሪ ገጽ → የማጠናከሪያ ቡድን ተቀላቀል → ኮዱን ጻፍ → ስምህን ምረጥ → ፒኑን ጻፍ።",
  "Teachers may run their own tutoring groups (extra lessons, revision, students from outside the school)": "መምህራን የራሳቸውን የማጠናከሪያ ቡድኖች ማካሄድ ይችላሉ (ተጨማሪ ትምህርት፣ ክለሳ፣ ከትምህርት ቤቱ ውጪ ያሉ ተማሪዎች)",
  "Teachers may also take students from the classes they teach": "መምህራን ከሚያስተምሯቸው ክፍሎችም ተማሪዎችን መውሰድ ይችላሉ",
  "A group is private to its teacher. It never appears in marks, report cards or the school's lists. ": "ቡድኑ የመምህሩ የግል ነው። በውጤት፣ በሪፖርት ካርድ ወይም በትምህርት ቤቱ ዝርዝሮች ውስጥ አይታይም። ",
  "You see below which groups exist and how many students they have.": "ምን ቡድኖች እንዳሉና ስንት ተማሪዎች እንዳሏቸው ከታች ያያሉ።",
  "Tutoring groups this year": "የዘንድሮ የማጠናከሪያ ቡድኖች",
  "Group": "ቡድን",
  "From outside the school": "ከትምህርት ቤቱ ውጪ",
  "No teacher has started a group yet.": "እስካሁን ቡድን የጀመረ መምህር የለም።",
  "Make a new code? The old one stops working. Students already in the group stay.": "አዲስ ኮድ ይሠራ? የድሮው መሥራት ያቆማል። በቡድኑ ውስጥ ያሉ ተማሪዎች ይቆያሉ።",
  "Delete this group? Its work goes, and students from outside the school who are in no other group are removed.": "ይህ ቡድን ይሰረዝ? ሥራው ይጠፋል፤ በሌላ ቡድን የሌሉ ከትምህርት ቤቱ ውጪ ያሉ ተማሪዎችም ይወገዳሉ።",
  // Sign-in with student IDs
  "Staff: your username. Students: the student ID on your card.": "ሠራተኞች፦ የተጠቃሚ ስምዎ። ተማሪዎች፦ በካርዳችሁ ላይ ያለው የተማሪ መለያ።",
  "Username or student ID": "የተጠቃሚ ስም ወይም የተማሪ መለያ",
  "Forgot your password? Staff: ask the school administrator. Students: ask your teacher for a new card.": "የይለፍ ቃል ረሱ? ሠራተኞች፦ የትምህርት ቤቱን አስተዳዳሪ ይጠይቁ። ተማሪዎች፦ መምህራችሁን አዲስ ካርድ ጠይቁ።",
  "Setup code": "የማዋቀሪያ ኮድ",
  "The server shows this one-time code when it starts (in its window and in setup-code.txt in the data folder). It keeps strangers from making themselves the administrator.": "ሰርቨሩ ሲጀምር ይህን የአንድ ጊዜ ኮድ ያሳያል (በመስኮቱና በዳታ ማህደሩ ውስጥ ባለው setup-code.txt)። እንግዶች ራሳቸውን አስተዳዳሪ እንዳያደርጉ ይከላከላል።",
  "Type the setup code above first": "መጀመሪያ ከላይ የማዋቀሪያ ኮዱን ይጻፉ",
  "Student ID": "የተማሪ መለያ",
  "Card": "ካርድ",
  "New password": "አዲስ የይለፍ ቃል",
  "Sign-in cards": "የመግቢያ ካርዶች",
  "New cards reset the students' passwords: the passwords they use now stop working. Continue?": "አዲስ ካርዶች የተማሪዎችን የይለፍ ቃል ይቀይራሉ፤ አሁን የሚጠቀሙበት መሥራት ያቆማል። ይቀጥል?",
  "Print now: these passwords are not shown again. Cut along the lines and give each student their card.": "አሁን ያትሙ፦ እነዚህ የይለፍ ቃሎች ዳግም አይታዩም። በመስመሩ ቆርጠው ለእያንዳንዱ ተማሪ ካርዱን ይስጡ።",
  "Write it down now: it is not shown again. The student chooses their own password when they sign in.": "አሁኑኑ ይጻፉት፦ ዳግም አይታይም። ተማሪው ሲገባ የራሱን የይለፍ ቃል ይመርጣል።",
  "Sign in with this student ID and password. You then choose your own password; this one stops working.": "በዚህ የተማሪ መለያና የይለፍ ቃል ይግቡ። ከዚያ የራስዎን የይለፍ ቃል ይመርጣሉ፤ ይህኛው መሥራት ያቆማል።",
  "This password is shown only now. Print the card or write it down.": "ይህ የይለፍ ቃል የሚታየው አሁን ብቻ ነው። ካርዱን ያትሙ ወይም ይጻፉት።",
  "Students of this school sign in as usual, choose ": "የዚህ ትምህርት ቤት ተማሪዎች እንደተለመደው ገብተው ",
  " and type the code.": " ን መርጠው ኮዱን ይጻፋሉ።",
  ". Give them the card you are shown: they sign in with that student ID and are in the group.": " ን ይጫኑ። የሚታየዎትን ካርድ ይስጧቸው፤ በዚያ የተማሪ መለያ ሲገቡ በቡድኑ ውስጥ ይሆናሉ።",
};
