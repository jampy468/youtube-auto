"""Long-form, value-first topic library for the daily pipeline (format 2).

Every theme provides:
- titles + thumbnail hooks (honest, matched to the content),
- three cold-open scenes: problem, promise, ground rules,
- five tools, each with intro / how-to steps / caveat narration,
- two workflow scenes that connect the tools,
- two common-mistake scenes,
- two recap scenes with subscribe CTA.

script_engine.build_scenes() turns a theme + chosen title into ~24 slides,
roughly 1,100-1,160 spoken words (about 6 minutes of neural narration, longer with the gTTS fallback).

The helpers at the bottom validate honest, paired title/hook candidates for
both base themes and weekly evolved topics.
"""
import re

DAILY_TOPICS = [
    {
        "theme": "ai_productivity",
        "format": 2,
        "label": "AI PRODUCTIVITY",
        "titles": [
            "5 AI Tools That Actually Save Me Hours Every Week",
            "My Honest AI Productivity Workflow (Free Tools First)",
            "Stop Doing These 5 Tasks Manually: Let AI Help",
            "How to Automate Your Week With AI (Step by Step)",
        ],
        "hooks": ["SAVE HOURS", "FREE FIRST", "5 AI TOOLS", "WORK SMARTER"],
        "openers": [
            {
                "title": "Your Week Is Leaking Hours",
                "subtitle": "Manual busywork adds up fast",
                "narration": "If your week feels packed but nothing important gets finished, the problem usually is not effort. It is a pile of small manual tasks that quietly eat your best hours.",
            },
            {
                "title": "This Is Not Hype",
                "subtitle": "A practical workflow you can copy",
                "narration": "In this video, I will walk through five AI tools that genuinely help with notes, automation, meetings, research, and presentations. No magic claims, just what each tool does well, how to use it, and where it falls short.",
            },
            {
                "title": "What You'll Learn",
                "subtitle": "Five tools, three steps each, honest limits",
                "narration": "For every tool, you will get a simple explanation, a three step way to use it, and the one caveat to watch out for. Stick around for the end, where I will show how to connect them into one weekly routine.",
            },
        ],
        "tools": [
            {
                "name": "Notion AI",
                "tagline": "AI writing and notes inside Notion",
                "intro": "First, Notion AI. If you already keep notes, docs, or project plans in Notion, it adds a writing and thinking assistant right where your work lives. It is best for turning messy notes into clear documents and summaries.",
                "steps": ["Paste messy notes or a rough draft", "Ask for a clear summary or action list", "Edit the result so it sounds like you"],
                "steps_narration": "Here is how to use it well. Paste your messy notes or a rough draft, then ask for a summary, an action list, or a clearer structure. The key third step is editing the result so it sounds like you. Treat it as a first draft, not the final answer.",
                "caveat": "AI drafts need a human check",
                "caveat_narration": "One watch out: Notion AI can confidently miss nuance or invent details. Always verify names, numbers, and deadlines before you share a document or send it to a client. It also only sees what you point it at, so keep your source notes nearby. Ask it to quote the exact line it used before you trust a summary.",
            },
            {
                "name": "Zapier",
                "tagline": "Connect apps and automate repetitive steps",
                "intro": "Second, Zapier. It connects the apps you already use, like email, spreadsheets, calendars, and task boards, so information moves without copy and paste. Its AI features help describe an automation in plain English and add AI steps to a workflow.",
                "steps": ["Pick one repetitive handoff", "Describe the trigger and the action", "Test with one real example first"],
                "steps_narration": "Start with one annoying handoff, for example, form responses going into a spreadsheet and a follow up email. Describe the trigger and the action, let Zapier assemble the workflow, and test it with a single real example before turning it on for everything.",
                "caveat": "Test before trusting it with volume",
                "caveat_narration": "Be careful with automation mistakes. A wrong field mapping can repeat hundreds of times. Test once, check the output, and keep a simple way to pause the workflow if something looks off. Write a one line note on what each automation does and who owns it. A workflow nobody understands is one you are afraid to edit or turn off.",
            },
            {
                "name": "Otter.ai",
                "tagline": "Automatic meeting notes and action items",
                "intro": "Third, Otter.ai. It joins meetings, transcribes the conversation, and produces a searchable summary with action items. It is especially useful if you take meeting notes by hand or forget what was decided after a call.",
                "steps": ["Connect your calendar or invite Otter", "Let it record and transcribe the call", "Skim the summary and assign action items"],
                "steps_narration": "Connect your calendar so Otter can join your calls, or paste in an existing recording. After the meeting, skim the summary instead of the full transcript, then copy the action items into your task list and assign an owner to each one.",
                "caveat": "Record only with consent",
                "caveat_narration": "Two watch outs: accuracy drops with heavy accents, background noise, or jargon, and you should always get consent before recording a meeting. Check the transcript for anything sensitive before sharing notes. If your team handles confidential information, check the recording policy first. Also turn off auto-join for sensitive calls, and rename notes right after the meeting.",
            },
            {
                "name": "Perplexity",
                "tagline": "AI search with cited sources",
                "intro": "Fourth, Perplexity. It answers questions by searching the web and showing sources next to its response. It is best for quick research and getting oriented on a topic, because you can check the citation instead of trusting a guess.",
                "steps": ["Ask a specific question", "Open the cited sources", "Save the key facts with links"],
                "steps_narration": "Use it like a research starting point. Ask a specific question instead of a vague one, open the cited sources to confirm the answer is current and relevant, and save the facts with their links. If sources disagree, that is your signal to dig deeper.",
                "caveat": "Citations can be misread or outdated",
                "caveat_narration": "Watch out: a citation does not automatically prove the summary is right. Sources can be outdated, quoted out of context, or low quality, so check the original page whenever the answer affects money, health, or legal decisions. When an answer looks surprisingly neat, ask a follow up for the opposing view. Check that the cited sources actually answer your exact question.",
            },
            {
                "name": "Gamma",
                "tagline": "Presentations from an outline",
                "intro": "Fifth, Gamma. It turns an outline or short brief into a presentation with layout and visuals. It is best when you need a clean draft deck fast for a team update, class, or client pitch, so you spend time improving the message instead of moving boxes.",
                "steps": ["Write a short outline first", "Generate and pick a simple layout", "Tighten every slide to one idea"],
                "steps_narration": "Write a short outline before you open Gamma: one line per slide. Generate the deck, choose a clean layout that does not distract from your point, then tighten every slide to one idea. Replace generic wording with your own examples.",
                "caveat": "Generated visuals still need checking",
                "caveat_narration": "Check charts, numbers, spelling, and any generated images before presenting. AI generated visuals can look polished while getting details wrong, and you want the slides to support your point, not embarrass you in the room. Export a PDF copy before you present, in case the venue has no internet. Also check that your outline is complete, since a pretty deck cannot fix a missing point.",
            },
        ],
        "workflow": [
            {
                "title": "Put It All Together",
                "subtitle": "A simple weekly routine",
                "narration": "Here is how the pieces fit into one weekly routine. On Monday, draft your plan and summarize last week's notes in Notion. Let Otter capture your meetings and push action items into Notion. Use Perplexity when you need facts, build the deck in Gamma, and let Zapier move updates and reminders between your calendar, email, and task board.",
            },
            {
                "title": "Start With One Handoff",
                "subtitle": "Automate one task this week",
                "narration": "Do not rebuild your entire workflow in a day. Pick the single task that annoys you most this week, automate just that handoff, and test it for a few days before adding another tool. Small reliable wins beat a complicated setup you cannot maintain.",
            },
        ],
        "mistakes": [
            {
                "title": "Mistake 1: Automating a Mess",
                "subtitle": "Fix the process before you automate",
                "narration": "The first common mistake is automating a messy process. If nobody knows who owns a task or what done looks like, AI will just help you do the wrong thing faster. Write down the steps and decision rules first.",
            },
            {
                "title": "Mistake 2: Copy Pasting AI Output",
                "subtitle": "Review before you send",
                "narration": "The second mistake is sending AI output without editing. Drafts from any tool can be generic, overconfident, or wrong on details. Read it aloud, check every fact and name, and put your own judgment in before anything goes to a colleague or client.",
            },
        ],
        "recap": [
            {
                "title": "Recap: Five Tools, One System",
                "subtitle": "Notes, automation, meetings, research, slides",
                "narration": "So here is the system: Notion AI for notes and drafts, Zapier for handoffs, Otter for meetings, Perplexity for sourced research, and Gamma for first pass presentations. Each one saves time only when you review the output and keep the task small.",
            },
            {
                "title": "Your Next Step",
                "subtitle": "Automate one task, then subscribe for honest guides",
                "narration": "Your next step is simple: choose one repetitive task and improve it this week. If this honest, step by step approach helps you, subscribe and check the description for the tools we mentioned. Thanks for watching, and I will see you in the next video.",
            },
        ],
    },
    {
        "theme": "ai_money",
        "format": 2,
        "label": "AI SERVICES",
        "titles": [
            "5 AI-Assisted Services Real Clients Will Pay For",
            "How to Start an AI Service Business (Realistic Steps)",
            "AI Freelancing for Beginners: Skills, Pricing and Pitfalls",
            "What Clients Actually Want From AI Help (No Hype)",
        ],
        "hooks": ["CLIENT SKILLS", "REAL STEPS", "HONEST GUIDE", "NO HYPE"],
        "openers": [
            {
                "title": "Let's Be Honest About AI Money",
                "subtitle": "No overnight riches, no guarantees",
                "narration": "Let's be honest about making money with AI. You will not get rich overnight, and nobody can guarantee income. What you can do is learn a useful service, find real clients, and charge for results you can actually deliver.",
            },
            {
                "title": "What This Video Covers",
                "subtitle": "Five services, practical steps, real caveats",
                "narration": "In this video, I will break down five realistic AI assisted services: writing and editing, local business automation, research briefings, simple websites, and faceless content systems. For each one, I will cover who it is for, how to start, and the risks to watch.",
            },
            {
                "title": "The Rule That Matters",
                "subtitle": "Sell outcomes, not tool names",
                "narration": "The rule that runs through all of this: clients do not pay for a list of AI tools. They pay to save time, get clearer communication, or solve a boring problem. Keep that in mind as we go through each service.",
            },
        ],
        "tools": [
            {
                "name": "Writing and Editing",
                "tagline": "Blog posts, emails, product descriptions",
                "intro": "The first service is writing and editing. Local businesses, coaches, and small software teams constantly need clear emails, blog posts, and product descriptions, and most do not have a dedicated writer on staff. AI helps you draft faster, but you are really selling judgment and reliability.",
                "steps": ["Pick one type of writing", "Build two or three sample pieces", "Offer a clear package and turnaround"],
                "steps_narration": "Choose one specific type of writing so you are not offering everything. Create two or three sample pieces for imaginary local businesses, then offer a simple package with a clear deliverable, revision count, and turnaround time. Charge a fixed project fee to start.",
                "caveat": "Quality and originality are on you",
                "caveat_narration": "Watch out: using AI to generate facts, testimonials, or product claims without checking them will damage trust and could get a client in trouble. Your editing, fact checking, and original examples are what make the work worth paying for. Get a short brief up front and agree on a simple revision limit before you start. Otherwise a project can drift into unpaid extra rounds that leave nobody happy.",
            },
            {
                "name": "Local Business Automation",
                "tagline": "Lead replies, booking reminders, review requests",
                "intro": "Second, practical automation for local businesses. Think salons, clinics, gyms, and tradespeople who lose enquiries because replies happen slowly. You can set up simple workflows that send a reply, share a booking link, and follow up after an appointment.",
                "steps": ["Map one messy customer touchpoint", "Build a simple automated flow", "Pilot it for two weeks and measure"],
                "steps_narration": "Pick one clear touchpoint, like missed calls or booking reminders, and map what should happen step by step. Build a simple flow with a tool like Zapier or a form plus email, test every branch, then offer a paid two week pilot and measure how many enquiries get answered or booked.",
                "caveat": "Privacy and permissions matter",
                "caveat_narration": "Be careful with customer data and message permissions. Only collect what the workflow needs, avoid sending spam, and follow the platform rules and local privacy laws. If you are unsure about a legal question, ask the client to check with their advisor. Include a clear opt-out in every automated message, and keep a simple log of what was sent. Then show the client how to switch the flow off in an emergency.",
            },
            {
                "name": "Research Briefings",
                "tagline": "Turn scattered sources into a clear summary",
                "intro": "Third, research briefings. Busy founders, consultants, and content creators often need a clear summary of a topic, competitor, or market. You can use AI search and summarization to compile a structured brief, then verify the sources yourself before delivering it.",
                "steps": ["Define the question and sections", "Gather and verify cited sources", "Deliver a two page brief with links"],
                "steps_narration": "Start by writing the exact questions the client wants answered and the sections of the brief. Use AI research tools to find leads, then open the original sources and verify every important fact. Deliver a short two page brief with links, key takeaways, and a list of open questions.",
                "caveat": "Never deliver unverified claims",
                "caveat_narration": "The biggest risk is confidently wrong research. Every number, quote, and recommendation should trace back to a source you actually opened. If you cannot verify a claim, remove it or label it clearly as an assumption. Add a short section listing your sources, assumptions, and what you did not cover. Clear scope protects both you and the client from surprises later.",
            },
            {
                "name": "Simple Websites",
                "tagline": "One-page sites for small businesses",
                "intro": "Fourth, simple websites. Many small businesses just need a clean one page site with their services, location, contact form, and a clear way to book or call. AI coding tools can help you build and edit it faster, even if you are not a full time developer.",
                "steps": ["Collect logo, text and contact details", "Build one clear page and test mobile", "Hand over the domain and basic training"],
                "steps_narration": "Collect the business name, services, hours, photos, and contact details before building anything. Create a simple one page site with an obvious call to action, check that it works on a phone, then walk the owner through how to update their hours or a special offer.",
                "caveat": "Do not promise what you cannot maintain",
                "caveat_narration": "Watch out for hidden upkeep. Show the client where the site is hosted, who owns the domain and accounts, and what happens if a plugin or form breaks. A smaller site you can maintain beats an impressive build that becomes a support nightmare. Spell out in writing what happens after launch, like updates, support, and hosting costs. That one page of terms prevents small requests from turning into free work.",
            },
            {
                "name": "Faceless Content Systems",
                "tagline": "Research, scripting, publishing workflow",
                "intro": "Fifth, faceless content systems. Organizations and solo creators sometimes want a reliable publishing workflow for short educational videos or social posts without appearing on camera. You can help with research, scripting, editing, and scheduling, using AI to speed up production.",
                "steps": ["Choose one niche and format", "Build a repeatable content pipeline", "Publish consistently and review performance"],
                "steps_narration": "Choose one narrow niche and one repeatable format, like a weekly three tip video. Build a checklist from research and script to recording, editing, captions, and scheduling, then publish consistently for several weeks and review what viewers actually watch and share.",
                "caveat": "Platform rules and originality",
                "caveat_narration": "Be honest about the content and follow each platform's rules on disclosure, copyright, and low quality repetitive uploads. AI can help with a draft, but generic mass produced posts hurt the brand. Add real research, examples, and a human edit before publishing. Set a cadence you can actually sustain every week. Agree on who approves drafts before publishing, so nothing goes out without the client's sign off.",
            },
        ],
        "workflow": [
            {
                "title": "How to Get Your First Client",
                "subtitle": "Samples first, then conversations",
                "narration": "To get your first client, do not lead with AI. Lead with the problem you solve. Show two or three realistic samples, talk to ten local businesses or creators you can actually help, and offer a small, low risk first project with a clear scope.",
            },
            {
                "title": "Price It Like a Service",
                "subtitle": "Fixed scope, fair rate, no income promises",
                "narration": "Price by the deliverable or the outcome, not by how fast AI helps you finish. A simple landing page, a writing package, or an automation pilot can each have a fixed price and scope. Start lower to earn testimonials, then raise your rate as results and referrals grow.",
            },
        ],
        "mistakes": [
            {
                "title": "Mistake 1: Hiding the AI",
                "subtitle": "Be transparent about how work gets done",
                "narration": "Do not hide how the work is made when the client needs to know, and never pretend AI output is handcrafted expertise it is not. Most clients are fine with AI assisted work when you are transparent, you own the quality, and the final result is accurate.",
            },
            {
                "title": "Mistake 2: Promising Results",
                "subtitle": "Sell the work, not guaranteed income",
                "narration": "Avoid promising specific earnings, follower counts, or rankings. Those depend on the market, the client's offer, and many things you cannot control. Promise clear deliverables, honest communication, and measurable work you can actually influence.",
            },
        ],
        "recap": [
            {
                "title": "Recap: Five Services to Learn",
                "subtitle": "Writing, automation, research, websites, content",
                "narration": "So the five services are writing and editing, local business automation, research briefings, simple websites, and faceless content systems. All of them use AI to work faster, and all of them depend on your judgment, communication, and careful checking.",
            },
            {
                "title": "Start Small, Be Honest",
                "subtitle": "One service, one sample, one conversation",
                "narration": "Pick one service, build one strong sample, and start one real conversation this week. Be honest about what AI does and what you do. If this practical approach helped, subscribe for more no hype guides. Thanks for watching, and good luck out there.",
            },
        ],
    },
    {
        "theme": "ai_research",
        "format": 2,
        "label": "AI RESEARCH",
        "titles": [
            "How to Research Anything Faster With AI (Without Getting Fooled)",
            "5 AI Research Tools Explained in Plain English",
            "My Honest AI Research Workflow: Question to Cited Answer",
            "Stop Trusting AI Answers Blindly: Do This Instead",
        ],
        "hooks": ["VERIFY SOURCES", "5 AI TOOLS", "CITED ANSWERS", "FACTS FIRST"],
        "openers": [
            {
                "title": "AI Search Can Mislead You",
                "subtitle": "Fast answers are not always right",
                "narration": "AI research tools are genuinely useful, but they can also sound confident while being wrong. If you are going to use them for school, work, or a business decision, you need a workflow that checks the answer instead of just repeating it.",
            },
            {
                "title": "What You'll Learn",
                "subtitle": "Five tools and a verification habit",
                "narration": "In the next few minutes, I will cover five research tools: Perplexity, Consensus, Elicit, NotebookLM, and Scite. For each one, you will learn what it is good at, how to use it, and the limitation that matters most.",
            },
            {
                "title": "The Golden Rule",
                "subtitle": "Use AI to find leads, not final truth",
                "narration": "Here is the golden rule before we start: use AI to find leads and structure your thinking, then verify important claims in the original source. An AI summary is a starting point, not a citation you can blindly trust.",
            },
        ],
        "tools": [
            {
                "name": "Perplexity",
                "tagline": "AI web search with citations",
                "intro": "First, Perplexity. It searches the web and answers with sources linked beside its response. It is best for getting oriented on a new topic, comparing options, or finding the official page you should read next.",
                "steps": ["Ask a narrow, specific question", "Open sources and check dates", "Save facts with their links"],
                "steps_narration": "Ask a narrow question like who makes this product or what changed in a recent update. Open the cited pages, check their dates and whether they are primary sources, and save important facts together with the link. Do not just screenshot the summary.",
                "caveat": "Summaries can misread sources",
                "caveat_narration": "Watch out: the summary can misread or oversimplify what a source says, and some results come from low quality pages. For anything important, read the relevant section of the original page before you rely on the answer. If a claim really matters, look for a second independent source that says the same thing. Two pages that copy each other are not two sources.",
            },
            {
                "name": "Consensus",
                "tagline": "Search academic papers by question",
                "intro": "Second, Consensus. You ask a research question and it pulls findings from published papers, showing how the evidence leans. It is best for getting a quick sense of what scholarly studies say about a health, psychology, or science question.",
                "steps": ["Ask a yes-or-no style question", "Check sample sizes and study types", "Open the original paper for details"],
                "steps_narration": "Ask a focused question, like whether a certain habit improves sleep. Look past the one line takeaway to see the study types and sample sizes, and open the original paper for the method and limits. One small study is not the same as a strong consensus.",
                "caveat": "Evidence quality varies widely",
                "caveat_narration": "A quick consensus chart can hide weak studies, small samples, or conflicts of interest. It is a map of the literature, not a doctor's advice. For medical decisions, talk to a qualified professional and bring the actual studies you find. Check who funded the studies and whether the sample was large enough to matter. A single small trial should not drive a big decision.",
            },
            {
                "name": "Elicit",
                "tagline": "Structured literature review tables",
                "intro": "Third, Elicit. It helps you work through multiple papers at once by extracting methods, findings, and limitations into a table. It is best for students, writers, and researchers who need to compare studies without reading every abstract from scratch.",
                "steps": ["Start from one good seed question", "Add papers and review extracted fields", "Verify each row against the paper"],
                "steps_narration": "Start with one clear research question, then add papers you already trust and relevant results the tool finds. Review the extracted fields and remove anything that does not belong, then spot check the important rows against the actual paper before you quote or cite them.",
                "caveat": "Extracted fields can be wrong",
                "caveat_narration": "Automated extraction makes mistakes, especially with unusual study designs or ambiguous wording. Never copy a table straight into your work. Keep the source links, check the details that matter, and note where you could not verify. Save your search terms, the date you ran the search, and the exact filters you used. A good literature table may need to be refreshed or explained later.",
            },
            {
                "name": "NotebookLM",
                "tagline": "Chat with your own documents",
                "intro": "Fourth, NotebookLM. You upload your own documents, notes, PDFs, or links, and it answers questions using those sources with citations. It is best for studying a fixed set of material, like lecture notes, a policy manual, or your own research pile.",
                "steps": ["Upload only reliable source documents", "Ask questions that cite passages", "Check the cited section in the source"],
                "steps_narration": "Upload a clean set of reliable documents and keep out anything you do not want it pulling from. Ask specific questions and open the cited passage to confirm it says what the answer claims. It is a study helper for your sources, not a replacement for understanding them.",
                "caveat": "Bad sources in, bad answers out",
                "caveat_narration": "If the uploaded documents are biased, outdated, or incomplete, the answers will inherit those problems. It also works best for synthesizing what you gave it, not for discovering outside facts. Label your notes clearly so you remember what is source material. When two documents disagree, ask it to lay out both positions side by side. Then open the citations yourself and decide which one fits your case.",
            },
            {
                "name": "Scite",
                "tagline": "See how papers cite and debate each other",
                "intro": "Fifth, Scite. It shows how later papers cite a study, including whether they support or challenge it. It is best for checking whether a single famous finding still holds up or has been criticized in follow up research.",
                "steps": ["Look up a key paper or claim", "Read supporting and contrasting citations", "Check the context of each citation"],
                "steps_narration": "Look up the paper behind a big claim, then scan the citations to see which studies support it and which challenge it. Open the context around a few citations, especially critical ones, so you understand why another researcher disagreed and whether the critique is strong.",
                "caveat": "Citation counts can be gamed",
                "caveat_narration": "A high citation count does not prove a paper is right, and citation labels can be imperfect. Use it as a signal of where the debate is, not a scoreboard of truth, and check who funded the research and how old it is. Look for retractions, corrections, or letters to the editor on the journal page. A paper can be widely cited and still have been withdrawn later.",
            },
        ],
        "workflow": [
            {
                "title": "A Simple Research Workflow",
                "subtitle": "Question, search, compare, verify",
                "narration": "Here is the workflow I would actually use. Frame your question in one sentence. Use Perplexity to orient yourself, Consensus or Elicit to survey the research, NotebookLM to organize your own documents, and Scite to check key papers. Then write your answer in your own words with links to sources.",
            },
            {
                "title": "The Verification Habit",
                "subtitle": "Open the source before you cite it",
                "narration": "Before anything goes into a report, script, or decision, open the source and confirm the claim. Write down the date, author, and one sentence on why it is credible. That habit takes a few extra minutes and prevents most embarrassing mistakes.",
            },
        ],
        "mistakes": [
            {
                "title": "Mistake 1: Asking Vague Questions",
                "subtitle": "Vague questions get vague answers",
                "narration": "Vague prompts get vague answers. Instead of asking what is the best option, ask what does current evidence say about this option for this specific use case. If the first answer is fuzzy, ask a narrower follow up or try a different source.",
            },
            {
                "title": "Mistake 2: Copying Conclusions",
                "subtitle": "Write your own synthesis with cited sources",
                "narration": "Do not copy an AI summary straight into your work. It flattens disagreements and can invent connections between studies. Use it to organize ideas, then write your own synthesis and cite the original sources you actually opened.",
            },
        ],
        "recap": [
            {
                "title": "Recap: Five Tools for Better Research",
                "subtitle": "Search, evidence, tables, docs, citations",
                "narration": "Quick recap: Perplexity for sourced web search, Consensus for a quick read on published research, Elicit for comparing papers, NotebookLM for your own documents, and Scite for checking how a paper has been cited.",
            },
            {
                "title": "Verify First, Then Cite",
                "subtitle": "Subscribe for more practical AI guides",
                "narration": "Use AI to research faster, but verify before you trust. If this guide saved you from a bad citation, subscribe for more practical AI tutorials. Thanks for watching, and happy researching.",
            },
        ],
    },
    {
        "theme": "ai_coding",
        "format": 2,
        "label": "AI CODING",
        "titles": [
            "How to Build a Small App With AI (Beginner Workflow)",
            "5 AI Coding Tools Explained: What They Do and Don't Do",
            "My Honest AI Coding Workflow (No Magic Claims)",
            "The AI Developer Workflow That Actually Works",
        ],
        "hooks": ["BUILD FASTER", "5 AI TOOLS", "TEST IT ALL", "CODE WITH AI"],
        "openers": [
            {
                "title": "AI Writes Code. You Still Own It.",
                "subtitle": "Speed is real, so are the bugs",
                "narration": "AI coding tools can absolutely save you hours, but they do not replace understanding what your app is supposed to do. If you skip testing and review, they will just help you create bugs faster.",
            },
            {
                "title": "What You'll Learn",
                "subtitle": "Five tools, practical workflow, real limits",
                "narration": "In this video, I will explain five AI coding tools: GitHub Copilot, ChatGPT or Claude, Cursor, v0, and Codeium or Continue. For each one, I will show what it is good for, a simple way to use it, and the mistake that trips up beginners.",
            },
            {
                "title": "The Workflow That Works",
                "subtitle": "Plan, build small, test, review",
                "narration": "The pattern is always the same: define a small piece of work, let the tool help you draft, test it yourself, and review the result before moving on. Small loops beat one giant prompt every time.",
            },
        ],
        "tools": [
            {
                "name": "GitHub Copilot",
                "tagline": "In-editor code suggestions and chat",
                "intro": "First, GitHub Copilot. It suggests code as you type and can answer questions about the file you are working on. It is best for reducing boilerplate, completing repetitive patterns, and getting unstuck when you are already coding in an editor like VS Code.",
                "steps": ["Write a clear comment or function name", "Accept and read the suggestion", "Run and test the code immediately"],
                "steps_narration": "Describe the function you want in a comment or a clear name, read the suggestion before accepting it, then run and test it right away. Never paste code you cannot explain into a real project. Use chat to ask why it chose a certain approach.",
                "caveat": "Suggestions can be outdated or insecure",
                "caveat_narration": "Suggestions can be subtly wrong, outdated, or insecure, especially around authentication, permissions, and money logic. Check dependencies, secrets, and error handling yourself, and treat generated tests with the same suspicion as the code. If a suggestion imports a library you do not recognize, check the current documentation before accepting it. Keep your lockfile committed so installs stay predictable.",
            },
            {
                "name": "ChatGPT and Claude",
                "tagline": "Plan, explain and debug in a chat",
                "intro": "Second, general chat assistants like ChatGPT or Claude. They are useful before you write code: to break a feature into small steps, explain an error message, compare approaches, or review a small function you paste in.",
                "steps": ["Share context, goal and constraints", "Ask for a plan before code", "Test each small change separately"],
                "steps_narration": "Show the assistant the goal, the technology you are using, and the exact error or snippet. Ask for a plan and trade offs before any code, then request one small change at a time. After each change, run your app and confirm the behavior before continuing.",
                "caveat": "It does not know your whole project",
                "caveat_narration": "The assistant only knows what you show it, so it can confidently suggest an interface that does not exist in your version or break a pattern used elsewhere. Paste real error messages, include versions, and never paste passwords, API keys, or private user data. If an answer feels off, ask it to restate your constraints and walk through its reasoning. Then test one small step before letting it rewrite anything else.",
            },
            {
                "name": "Cursor",
                "tagline": "AI-first editor for multi-file edits",
                "intro": "Third, Cursor. It looks like a familiar code editor, but it can read your project context and make edits across multiple files. It is best when you are working on an existing codebase and want help refactoring or adding a feature that spans more than one file.",
                "steps": ["Describe the feature and files involved", "Review the proposed diff carefully", "Run tests and check the app manually"],
                "steps_narration": "Explain the feature and point it at the right files, then read the proposed diff line by line before accepting. After the edit, run your tests and open the app yourself to check the actual behavior. If the change is large, ask it to split the work into smaller steps.",
                "caveat": "Big diffs hide bugs",
                "caveat_narration": "Large automated edits can change things you did not intend, rename shared functions, or quietly delete important checks. Keep commits small, review diffs carefully, and keep a version control checkpoint so you can undo mistakes quickly. Before a big edit, create a new branch or a commit you can return to. Run the app once after every couple of files it changes.",
            },
            {
                "name": "v0",
                "tagline": "Generate and iterate interfaces from prompts",
                "intro": "Fourth, v0. It generates web interface components from prompts or screenshots and lets you iterate on the design. It is best for quickly trying out layouts, landing pages, and reusable interface pieces when you want a visual starting point.",
                "steps": ["Describe the screen and its purpose", "Iterate on layout and copy", "Export and wire up real logic yourself"],
                "steps_narration": "Describe the screen, who uses it, and the key action you want. Iterate on the layout and copy until it is clear on both desktop and mobile, then export the code and connect it to your real data and authentication. Treat it as a head start, not a finished product.",
                "caveat": "A nice interface is not automatically accessible",
                "caveat_narration": "Generated interfaces can look polished while missing keyboard navigation, good contrast, proper labels, and error states. Check accessibility and mobile behavior yourself, and do not ship placeholder text or fake buttons in a live product. Check how the exported components handle loading, empty, and error states. Generated demos often show only the happy path.",
            },
            {
                "name": "Codeium and Continue",
                "tagline": "Free autocomplete and chat options",
                "intro": "Fifth, free options like Codeium or Continue. They bring AI autocomplete or chat into your editor without a paid plan, and Continue lets you connect different models. They are best for learning, side projects, and experimenting with what helps your own workflow.",
                "steps": ["Install the editor extension", "Pick one model and set limits", "Measure whether it actually helps"],
                "steps_narration": "Install the extension, connect a model you are allowed to use, and set clear limits on what you send. Compare a small task with and without the tool. If you are spending more time fixing suggestions than writing code, change the tool or your prompt instead of pushing through.",
                "caveat": "Privacy and your data",
                "caveat_narration": "Check where your code and prompts are stored and whether the tool uses them for training. Do not connect work repositories unless your organization allows it, and keep secrets out of prompts and configuration files. Read the extension's permissions and settings before you sign in. Then compare one real task with and without it to see whether it truly saves time.",
            },
        ],
        "workflow": [
            {
                "title": "Build a Tiny App End to End",
                "subtitle": "Idea, plan, build, test, polish",
                "narration": "Here is a realistic loop for a small app, like a bookmark saver. Write down the one job it does. Ask a chat model for a simple plan and data structure. Use Cursor or Copilot to build one piece at a time, generate the interface with v0 if you want a quick start, and test after every change.",
            },
            {
                "title": "Know When to Stop",
                "subtitle": "A small working app beats a big broken one",
                "narration": "Stop adding features before the core works. A simple app that saves a bookmark correctly is more valuable than a fancy dashboard that loses data. Keep a checklist of what is done, commit your code often, and only ship when the main path works.",
            },
        ],
        "mistakes": [
            {
                "title": "Mistake 1: Prompts Too Big",
                "subtitle": "Ask for one feature at a time",
                "narration": "The biggest beginner mistake is asking for a whole app in one prompt and accepting a wall of code. Break the work into tiny steps, verify each one, and learn what the code is doing as you go.",
            },
            {
                "title": "Mistake 2: Skipping Tests",
                "subtitle": "If you did not run it, it is not done",
                "narration": "AI can write tests too, but you still need to run them and see them fail and pass for the right reasons. At minimum, manually test the main user path and the error cases you expect before sharing a link.",
            },
        ],
        "recap": [
            {
                "title": "Recap: Five Coding Tools",
                "subtitle": "Copilot, chat assistants, Cursor, v0, free options",
                "narration": "Recap: Copilot for in editor suggestions, ChatGPT or Claude for planning and explanations, Cursor for multi file edits, v0 for interface drafts, and Codeium or Continue for free options. The tools help, but your testing and review keep the project safe.",
            },
            {
                "title": "Build Small, Test Often",
                "subtitle": "Subscribe for more honest AI tutorials",
                "narration": "Pick one tiny app idea and build it step by step this week. If you want more honest, practical AI workflows without the hype, subscribe and share this with a friend who is learning to code. Thanks for watching.",
            },
        ],
    },
    {
        "theme": "ai_creative",
        "format": 2,
        "label": "AI CREATIVE",
        "titles": [
            "5 AI Creative Tools for Real Projects (Not Just Hype)",
            "How to Create Better AI Images Without Breaking the Rules",
            "My Honest AI Creative Workflow: Idea to Finished Asset",
            "AI Video, Images and Music: What's Useful and What's Risky",
        ],
        "hooks": ["REAL PROJECTS", "KNOW THE RULES", "CREATE SMARTER", "WHAT'S RISKY"],
        "openers": [
            {
                "title": "Creativity Is Easy Now. Trust Isn't.",
                "subtitle": "Powerful tools come with rules",
                "narration": "AI creative tools can produce images, voiceovers, music, and video in minutes. That is genuinely exciting, but there are real rules around copyright, disclosure, and respecting real people. Let's look at what is actually useful and what to avoid.",
            },
            {
                "title": "What This Video Covers",
                "subtitle": "Five tools, real use cases, honest limits",
                "narration": "In this video, I will go through five creative tools: Midjourney or similar image generators, Canva, Runway or similar video tools, ElevenLabs, and Suno. For each one, I will cover what it is good for, how to use it, and the risk to understand.",
            },
            {
                "title": "Rule One: Respect People and Rights",
                "subtitle": "Do not clone real people or copy protected work",
                "narration": "Before we start, three ground rules: do not make realistic images of real people doing or saying things they did not, do not copy another creator's exact work or a brand's protected logo, and always disclose AI where your audience or platform expects it.",
            },
        ],
        "tools": [
            {
                "name": "Midjourney",
                "tagline": "High-quality image generation from prompts",
                "intro": "First, Midjourney. It generates polished images from text prompts and lets you iterate on style, lighting, and composition. It is best for moodboards, illustrations, textures, and concept images for a real project, not for pretending something happened.",
                "steps": ["Write a clear subject and style prompt", "Generate variations and pick a direction", "Upscale and check details before use"],
                "steps_narration": "Describe the subject, setting, lighting, and style in plain words, then generate a few variations and pick a direction. Iterate with small changes instead of rewriting everything. Before using an image, check hands, text, reflections, and background details for obvious errors.",
                "caveat": "Style, likeness and accuracy risks",
                "caveat_narration": "Do not prompt with a real person's name or face to make it look like them, and do not ask for an exact living artist's style or a brand's logo. Generated images can also miscount and misspell, so check every detail you plan to publish. Keep the prompts and saved outputs for every image you publish. If a client or platform asks how it was made, you can show the exact steps.",
            },
            {
                "name": "Canva",
                "tagline": "Design templates with AI-assisted edits",
                "intro": "Second, Canva. It is a design tool with templates and AI features like background removal, text suggestions, and layout resizing. It is best for social posts, simple thumbnails, presentations, and quick edits when you need a clean result without a design team.",
                "steps": ["Start from a simple template", "Replace every placeholder with your content", "Check contrast, spelling and image rights"],
                "steps_narration": "Start from a simple template that fits the format, replace every placeholder with your own text and images, and check the design at the size people will actually see it. Delete decorative elements that do not help the message, and make sure the main text is readable on a phone.",
                "caveat": "Check licenses on stock assets",
                "caveat_narration": "Just because something is inside a template does not mean you can use it everywhere. Check the license on stock photos, music, fonts, and icons, especially for client work or merchandise, and only upload images you have the right to use. Keep your own copy of the finished files and a note of where each asset came from. Templates change, and a stock item can be removed or relicensed.",
            },
            {
                "name": "Runway",
                "tagline": "AI video generation and editing tools",
                "intro": "Third, Runway. It offers AI video generation and editing features like background removal, motion effects, and text to video clips. It is best for short stylized shots, b-roll concepts, and experimentation, while being clear about what AI generated.",
                "steps": ["Plan a short clip with a purpose", "Generate several takes and pick the cleanest", "Disclose AI footage in the description"],
                "steps_narration": "Plan a short clip with a clear purpose, like five seconds of stylized background visuals. Generate a few takes, choose the one with the fewest visual glitches, and label it as AI generated when the platform expects disclosure. Always verify you have the rights to any reference image you upload.",
                "caveat": "Glitches and realistic fakes",
                "caveat_narration": "AI video can wobble, morph, or produce disturbing faces and hands, so review every second before publishing. And never create realistic footage of real people or events that did not happen. Realistic synthetic media can mislead viewers and violate platform rules. Save the takes you like to your own drive right away. Generations can expire or look different when the service updates its models.",
            },
            {
                "name": "ElevenLabs",
                "tagline": "Realistic text-to-speech and audio tools",
                "intro": "Fourth, ElevenLabs. It turns text into natural sounding speech and offers audio tools like voice design and dubbing. It is best for explainers, narrated videos, and accessibility, especially when you want clearer pacing than basic text to speech.",
                "steps": ["Use your own voice or a licensed voice", "Paste text and adjust pacing", "Listen back for pronunciation errors"],
                "steps_narration": "Use your own recorded voice or a voice you have permission to use, paste your script in short paragraphs, and adjust the speed and pauses. Listen back with headphones for mispronounced names, odd emphasis, and awkward silences before finalizing your audio.",
                "caveat": "Never clone someone without consent",
                "caveat_narration": "Cloning a real person's voice without their explicit permission is a serious no. Do not use a public figure's voice to imply endorsement, and do not let a synthetic voice say things the real speaker never agreed to. Keep your scripts accurate and clearly disclosed. Keep a short written record of consent and license terms for every voice you use. That is especially important for client work and anything paid.",
            },
            {
                "name": "Suno",
                "tagline": "AI music generation from prompts",
                "intro": "Fifth, Suno. It generates songs and instrumental tracks from text prompts. It is best for personal projects, rough demos, or background music ideas when you do not need a specific commercial track, and paid plans usually matter for commercial use.",
                "steps": ["Describe mood, tempo and genre", "Generate options and choose the best", "Read the license terms for your use"],
                "steps_narration": "Describe the mood, tempo, genre, and whether you need vocals or an instrumental. Generate a few options and pick the one that fits your edit, then read the platform's current license terms before using it in a monetized video or client project. Terms can change, so save a screenshot.",
                "caveat": "Do not imitate artists or songs",
                "caveat_narration": "Do not prompt it to sound exactly like a specific artist or song, and do not upload copyrighted music you do not own. AI music also raises copyright questions that are still evolving, so check the rules of the platform and the terms of the service before publishing. Write down the prompt, model version, and date for each track you keep. If questions about how it was made come up later, you will have receipts.",
            },
        ],
        "workflow": [
            {
                "title": "A Real Creative Workflow",
                "subtitle": "Brief, draft, refine, check rights",
                "narration": "Here is how these tools fit into a real project. Start with a one line brief. Use Midjourney for a moodboard and Canva to lay out the design, then generate only the short video clips you actually need in Runway, and add narration with ElevenLabs. If you need music, try Suno and check its license before you publish.",
            },
            {
                "title": "Make It Feel Human",
                "subtitle": "Add your own taste and real facts",
                "narration": "Tools can make assets, but they cannot give the project a point of view. Choose one clear message, cut anything that does not support it, and add your own examples, captions, and judgment. That is what makes a creative project worth watching.",
            },
        ],
        "mistakes": [
            {
                "title": "Mistake 1: Publishing the First Output",
                "subtitle": "Iterate and inspect details",
                "narration": "The first generation is rarely the best one. Look closely for mistakes, generate variations, and edit with purpose. If you can spot the flaw in five seconds, so can your audience.",
            },
            {
                "title": "Mistake 2: Ignoring Disclosure and Copyright",
                "subtitle": "Know the rules before you post",
                "narration": "Fast content is not an excuse to skip licenses, consent, or AI disclosure. Read the platform's rules, keep a record of assets you have the right to use, and when in doubt, choose the option you can explain to a client or audience.",
            },
        ],
        "recap": [
            {
                "title": "Recap: Five Creative Tools",
                "subtitle": "Images, design, video, voice, music",
                "narration": "Recap: Midjourney for concept images, Canva for fast design, Runway for short AI video, ElevenLabs for natural voice, and Suno for music ideas. Each one saves time, and each one comes with rules about likeness, ownership, and disclosure.",
            },
            {
                "title": "Create With Permission, Not Fear",
                "subtitle": "Subscribe for more honest AI guides",
                "narration": "You can create a lot with these tools without crossing lines: use your own ideas, respect real people, check licenses, and be transparent with your audience. Subscribe for more practical AI guides, and I will see you in the next video.",
            },
        ],
    },
]

# ---------------------------------------------------------------------------
# Honest title / hook validation (shared by daily_automation and evolve)
# ---------------------------------------------------------------------------
TITLE_MIN_LEN = 30
TITLE_MAX_LEN = 70
HOOK_MAX_LEN = 16

_BANNED_TITLE_PATTERNS = [
    r"\$\s*\d",
    r"\b(make|earn|making|earning)\b.*\b(\$|money|income|dollars)\b",
    r"\bguarantee[ds]?\b",
    r"\bpassive income\b",
    r"\bget rich\b",
    r"\bfree money\b",
    r"\b\d+\s*x\b",
    r"\b(obsolete|replac(e|es|ed|ing)|destroy(s|ed|ing)?|cheating|secret|hacks?|unlimited|viral|clickbait)\b",
    r"\b(19|20)\d{2}\b",
    r"\b(insane|mind[- ]blowing|shocking|you won'?t believe)\b",
    r"\bstop paying\b",
    r"\b(salary|salaries)\b.*\b(gone|obsolete|replaced)\b",
    r"\b(destroy(s|ed|ing)?|kill(s|ed|ing)?|steal(s|ing)?|eliminat(e|es|ed|ing))\b.*\b(jobs?|careers?|salaries|workers?|teams?)\b",
]
_BANNED_HOOK_WORDS = {"MONEY", "INCOME", "RICH", "GUARANTEED", "SECRET", "HACK", "HACKS", "CHEAT", "CHEATING", "VIRAL"}


def is_valid_title(title):
    """True when a title is specific, honest, and within YouTube-friendly length."""
    if not isinstance(title, str):
        return False
    clean = " ".join(title.split())
    if not (TITLE_MIN_LEN <= len(clean) <= TITLE_MAX_LEN):
        return False
    return not any(re.search(p, clean, flags=re.I) for p in _BANNED_TITLE_PATTERNS)


def is_valid_hook(hook):
    """True for a short, uppercase 2-4 word thumbnail hook (fits 168x94)."""
    if not isinstance(hook, str):
        return False
    clean = hook.strip()
    if not (3 <= len(clean) <= HOOK_MAX_LEN):
        return False
    words = clean.split()
    if not (2 <= len(words) <= 4):
        return False
    if any(word in _BANNED_HOOK_WORDS for word in words):
        return False
    return bool(re.fullmatch(r"[A-Z0-9][A-Z0-9' &-]*", clean))


def is_valid_pair(title, hook):
    return is_valid_title(title) and is_valid_hook(hook)
