# Career Compass: Explained Simply

*A guide anyone can understand. No computer experience needed.*

---

## Contents

1. [What is Career Compass?](#1-what-is-career-compass)
2. [A story to understand it](#2-a-story-to-understand-it)
3. [How to start the app](#3-how-to-start-the-app)
4. [The pages, one by one](#4-the-pages-one-by-one)
5. [How the score works](#5-how-the-score-works)
6. [What is "synthetic data"?](#6-what-is-synthetic-data)
7. [What does "deploy" mean?](#7-what-does-deploy-mean)
8. [Is my information safe?](#8-is-my-information-safe)
9. [What's inside the project folder?](#9-whats-inside-the-project-folder)
10. [Word dictionary](#10-word-dictionary)
11. [Questions people often ask](#11-questions-people-often-ask)
12. [Things the app cannot do](#12-things-the-app-cannot-do)

---

## 1. What is Career Compass?

Career Compass is a computer program that helps people who are looking for a job.

It reads two things:

| Thing | What it is |
|---|---|
| 📄 **Your resume** | A page about **you**: what you studied, where you worked and what you know how to do. |
| 📋 **A job description** | A page from a company saying what **they want**: "We need someone who knows Python and SQL…" |

Then it tells you:

- ✅ **What matches.** "You have these skills the job wants."
- ❌ **What's missing.** "The job wants these skills, but your resume doesn't show them."
- 📚 **What to learn next.** "Learn these first, and here's a project idea and a free guide."
- 🔢 **A score out of 100** showing how close your resume is to the job.

> A **compass** helps you find the right direction when you're lost. Career Compass helps you find the right direction for your career.

---

## 2. A story to understand it

Meet **Riya**. Riya wants to join the school football team.

The coach puts up a notice:

> **Wanted:** a player who can
> - ⚽ kick well **(must have)**
> - 🏃 run fast **(must have)**
> - 🥅 play as goalkeeper **(nice to have)**

Riya writes down what she can do:

> - I can kick well ⚽
> - I can run fast 🏃
> - I can play basketball 🏀

Now Riya compares the two lists:

| Coach wants | Does Riya have it? |
|---|---|
| Kick well (must have) | ✅ Yes |
| Run fast (must have) | ✅ Yes |
| Goalkeeper (nice to have) | ❌ No, so this is something to practise |

Riya has **both** must-haves. She's missing only one nice-to-have, so she's a **good match**. Now she knows exactly what to practise: goalkeeping.

**Career Compass does exactly this**, except:

- the coach's notice is a **job description**;
- Riya's list is a **resume**;
- the computer does the comparing for you, in a few seconds.

---

## 3. How to start the app

You only need to follow these steps. You don't need to understand them.

### Step 1: Open the terminal

In **VS Code**, click the menu **Terminal → New Terminal**. A box opens at the bottom of the screen where you can type commands.

### Step 2: Go into the project folder

Type this and press **Enter**:

```
cd career-compass
```

> `cd` means "**c**hange **d**irectory", which is computer language for "go into this folder".

### Step 3: Switch on the project's toolbox

Type this and press **Enter**:

```
.venv\Scripts\activate
```

You'll see `(.venv)` appear at the start of the line. That means it worked.

> `.venv` is a box where all the tools this project needs are kept, so they don't get mixed up with other projects on your computer.

### Step 4: Start the app

Type this and press **Enter**:

```
streamlit run app.py
```

Your web browser opens the app. If it doesn't, open your browser and go to **http://localhost:8501**.

### Step 5: Stop the app when you're done

Click inside the terminal and press **Ctrl + C**.

---

## 4. The pages, one by one

On the left side of the app there's a **menu** with these pages.

### 🏠 Home
The welcome page. It explains what the app does.

### 📄 1. Resume Analysis: "Tell the app about yourself"
1. Give the app a resume. You can:
   - **upload** a file (PDF, Word or text);
   - **paste** the words in;
   - or pick a **sample** (a pretend resume; see [section 6](#6-what-is-synthetic-data)).
2. Click **Extract information**. The app reads the resume and finds your skills, your years of work and your education.
3. **Check its work.** Computers make mistakes sometimes. Remove wrong skills, add missing ones and fix the years.
4. Click **Confirm profile**. This means "Yes, this is correct."

### 🎯 2. Job Match & Gaps: "Compare yourself with a job"
1. Give the app a job description (paste it, upload it, or pick a sample).
2. Click **Analyse job description**. The app finds what the job **must have** and what is just **nice to have**.
3. Check that list and fix it if needed.
4. Click **Run match**.

Then you'll see:

| What you see | What it means |
|---|---|
| 🔢 **The score** | How close you are to the job, out of 100 |
| ✅ Matched | You have this skill |
| 🟢 Inferred | You didn't write it, but another skill you have proves it. (Like: you can ride a bicycle, so you can obviously balance.) |
| 🟡 Partial | You have a skill that's similar, like a cousin skill. (Like: you play cricket, and the job wants baseball. Not the same, but close!) |
| ❌ Missing | You don't have this one yet |
| 📚 **Learning priorities** | What to learn, in order: most important first |
| 🔍 **Evidence map** | For each thing the job asks for, the line in your resume that comes closest |
| 💾 **Save & export** | Save the result, or download a report to keep |

### ⚖️ 3. Role Comparison: "Which job suits me best?"
Compare yourself with **many jobs at once**. You'll see which job fits you best, and which skills **lots of jobs** want that you don't have yet. Those are great ones to learn.

### 📊 4. Career Dashboard: "My progress"
- See all your skills in a chart.
- See results you saved earlier.
- **Learning plan:** a to-do list of skills to learn. Mark each one *Not started*, *In progress* or *Done*, like ticking off homework. ✔️
- **Your data:** download everything the app saved, or delete it all.

### 📈 5. Skill Market Trends: "What skills are popular?"
Looks at lots of job adverts and shows:
- which skills are asked for the most;
- which skills are becoming **more** popular 📈 or **less** popular 📉;
- which skills are usually asked for **together**;
- groups of similar jobs.

⚠️ **Important:** the job adverts here are **pretend** ([section 6](#6-what-is-synthetic-data)). The charts show how the tool works. They are **not** real news about the job world.

### 📜 Method, Data & Privacy
Explains how everything works and how your information is kept safe.

---

## 5. How the score works

Think of the score like a **school report card**. Your final mark is made from **5 subjects**, and some subjects count more than others.

| "Subject" | How much it counts | Question it answers |
|---|---:|---|
| 1️⃣ Must-have skills | **45%** (the biggest part) | Do you have the skills the job **needs**? |
| 2️⃣ Nice-to-have skills | 15% | Do you have the **extra** skills it would like? |
| 3️⃣ Experience | 15% | Have you worked long enough? |
| 4️⃣ Education | 10% | Do you have the degree it asks for? |
| 5️⃣ Word similarity | 15% | Do your resume and the job use similar words? |

**How skills earn points:**

| You have… | Points |
|---|---:|
| The exact skill ✅ | 1 full point |
| A skill that proves it 🟢 | 1 full point |
| A cousin skill 🟡 | ½ point |
| Nothing ❌ | 0 points |

**An example.** The job needs 4 skills. You have 3 exactly and 1 cousin skill:

> 1 + 1 + 1 + ½ = **3½ points out of 4**. That's **88%** for "must-have skills".

**What if the job doesn't mention something?** If the job never says how many years of experience it wants, that subject is simply **skipped**. It's not counted as a zero. That's fair.

**What the colours mean:**

| Score | Meaning |
|---|---|
| 75 – 100 | 🟢 Strong alignment: a very close match |
| 55 – 74 | 🟢 Good alignment |
| 35 – 54 | 🟡 Partial alignment: some important gaps |
| 0 – 34 | 🔴 Limited alignment: lots to learn first |

> ⚠️ **The score does NOT tell you whether you'll get the job.** Real people decide that, and they look at many things the app can't see. The score only shows how similar the two pieces of writing are.

---

## 6. What is "synthetic data"?

### The simple answer

**Synthetic data = pretend data.**

It looks real, but it's **made up by a computer program**. No real person, company or job is in it.

### An example you already know

Think of **toy money in a board game** 💵🎲:

- It looks like money.
- You can play with it, count it and practise with it.
- But it isn't real money, and nobody gets hurt if you lose it.

Synthetic data is the same idea: **realistic enough to practise with, but completely pretend.**

### Why did we use pretend data?

1. **Privacy.** Real resumes contain real people's names, phone numbers and life stories. We must never share those without permission. Pretend people have no privacy to protect.
2. **You can try the app straight away**, even if you don't have a resume ready.
3. **We can check the app's homework.** Because *we* made up the pretend resumes, we know the right answers. ("This resume has exactly these 12 skills.") So we can test whether the app finds them all, like a teacher with an answer key. 📝

### What pretend data is in the project?

Everything is in the folder **`data/synthetic/`**:

| File or folder | What's inside | How many |
|---|---|---|
| `resumes/` | Pretend resumes of pretend people | 14 |
| `job_descriptions/` | Pretend job adverts from pretend companies | 16 |
| `job_postings.csv` | A big table of pretend job adverts with dates (2023 – 2026), for the trends page | 1,422 |
| `ground_truth.json` | The **answer key**: the correct skills, years and education for each pretend document | 1 file |

### How can you tell it's pretend?

- Company names are invented, like *"Kestrel Logistics"* or *"Bluefen Health"*.
- Emails end in **`@example.com`**. That address is officially reserved for examples and never belongs to a real person.
- Phone numbers use **555**, a number range kept for pretend use (like in films).
- The app shows a 🧪 **"SYNTHETIC sample"** label whenever you use one.

### Can I make the pretend data again?

Yes. This command rebuilds it exactly the same way every time:

```
python scripts/generate_synthetic_data.py
```

> It's like a recipe 🍪: follow the same recipe and you get the same cookies every time.

### One important warning

The **trends page** (📈) uses pretend job adverts. In those adverts we *decided* that some skills would become more popular over time, for example AI chatbot skills. So when the chart shows them rising, it's only showing what we put in, **not real news about jobs**. To see real trends, you would upload real job advert data, and only data you're allowed to use.

---

## 7. What does "deploy" mean?

### The simple answer

**Deploy = put your app on the internet so other people can use it.**

### Where is the app right now?

Right now the app runs **only on your computer**. The address you open is:

```
http://localhost:8501
```

- **localhost** means "this computer". Only you can open it.
- **8501** is like a door number on your computer that the app uses.

If your friend types that same address on *their* computer, it won't work, because it points to *their* computer, not yours.

### A story to understand it 🎂

| | Cake | Your app |
|---|---|---|
| **Now** | You baked a cake **in your kitchen**. Only people in your house can eat it. | The app runs **on your computer**. Only you can use it. |
| **Deployed** | You put the cake **in a shop window**. Anyone walking by can buy a slice. | The app runs on **a computer on the internet**. Anyone with the link can use it. |

### What happens when you deploy?

1. You copy your project to a **server**: a computer that is always switched on and connected to the internet.
2. The server runs your app all day and night.
3. You get a **web address**, like `https://your-app-name.example.app`, that you can share with anyone.

One common free option for apps like this is **Streamlit Community Cloud**. You put your code on **GitHub** (a website for storing code), and it runs the app for you.

### Is this app ready to deploy for the public? Not yet ⚠️

Before letting **other people** put **their real resumes** in, a few safety jobs need doing:

| Problem | Why it matters | What would fix it |
|---|---|---|
| 🔐 **No login** | Anyone with the link could see the saved results | Add a login, so each person sees only their own |
| 🗄️ **One shared notebook** | The app saves results in one database file. Online, every visitor would write in the **same** notebook. | Give each person their own separate space |
| 💾 **Saved data can vanish** | Free cloud servers often wipe their files when they restart | Use a proper online database |
| 📜 **Privacy rules** | People need to know what happens to their resume | Write a privacy notice and say how long data is kept |
| 🔒 **Secure connection** | Information should travel safely | Use `https://` (most hosting gives you this automatically) |

### So what's the safe choice?

| You want to… | Is it OK? |
|---|---|
| Use it yourself on your computer | ✅ Yes, it's ready right now |
| Show it in an interview or portfolio using only the **pretend samples** | ✅ Yes, deploying a demo like this is fine |
| Let strangers upload their **real** resumes | ⚠️ Not yet. Do the safety jobs in the table above first. |

> 💡 Deploying means **publishing**: once something is on the internet, other people can see it. Always think twice before putting anything online.

---

## 8. Is my information safe?

On your own computer, yes. Here's what the app does with each piece of information:

| Your information | What the app does with it |
|---|---|
| 📄 Your resume file and its words | Reads it **in memory only**, like reading a note without photocopying it. **Never saved.** |
| 👤 Your name, email, phone | Shown to you on screen only. **Never saved**, and **never put in reports.** |
| 💾 Results you choose to save | Only the skill names, the score and the job advert are saved, in a file on **your** computer. |
| 🗑️ Want it gone? | **Career Dashboard → Your data → Delete all saved data** |
| 🧹 Want to clear the screen? | Click **Clear this session** in the left menu |

The app also **doesn't send your information anywhere on the internet.** Everything happens on your computer.

---

## 9. What's inside the project folder?

Think of the project like a **house** 🏠, where each room has a job:

| Folder or file | Room in the house | What it does |
|---|---|---|
| `app.py` | 🚪 Front door | Starts the app and shows the menu |
| `app_pages/` | 🛋️ Rooms | One file for each page you see |
| `career_compass/` | 🧠 Brain / engine room | The thinking: reading resumes, finding skills, scoring |
| `data/reference/` | 📚 Library | The list of 185 skills the app knows, and learning tips |
| `data/synthetic/` | 🧸 Toy box | The pretend data for practising |
| `scripts/` | 🧰 Toolbox | Helper programs: make pretend data, test accuracy, download extras |
| `tests/` | ✅ Inspector | 117 automatic checks that make sure everything works |
| `docs/` | 📖 Instruction books | Guides like this one |
| `evaluation/` | 📝 Report card | Results of the accuracy test |
| `requirements.txt` | 🛒 Shopping list | The tools the project needs to be installed |
| `.venv/` | 🧳 Toolbox bag | Where those tools are kept, just for this project |
| `storage/` | 🗄️ Filing cabinet | Your saved results. It appears once you save something. |

---

## 10. Word dictionary

| Word | Simple meaning |
|---|---|
| **App** | A program you use on a computer or phone |
| **Resume / CV** | A page about you: your studies, jobs and skills |
| **Job description (JD)** | A company's advert saying what kind of person it needs |
| **Skill** | Something you know how to do, like Python, Excel or teamwork |
| **Must-have / required** | Something the job **really needs** |
| **Nice-to-have / preferred** | Something that's a **bonus**, but not essential |
| **Score** | A number out of 100 showing how close the resume is to the job |
| **Gap** | A skill the job wants that you don't have yet |
| **Synthetic data** | Pretend data made by a computer, for practice |
| **Real data** | Information about real people or real companies |
| **Deploy** | Put an app on the internet so others can use it |
| **localhost** | "This computer". An address only you can open. |
| **Server** | A computer that is always on and connected to the internet, running apps for other people |
| **Terminal** | A box where you type commands to the computer |
| **Database** | An organised notebook where the computer saves information |
| **PDF / DOCX** | Types of document files (PDF is often for printing; DOCX is a Word file) |
| **Python** | A programming language. Career Compass is written in it. |
| **Streamlit** | A tool that turns Python programs into web pages with buttons and charts |
| **TF-IDF** | A way to compare two pieces of writing by counting the **important words** they share |
| **Embeddings** | A smarter way to compare writing by its **meaning**, not just its words. (It knows "built prediction models" is close to "machine learning".) Optional extra. |
| **Taxonomy** | A big organised list. Here, the list of 185 skills and their other names (for example, "sklearn" is another name for "scikit-learn"). |
| **Test** | An automatic check that the program gives the right answer |
| **Evaluation** | Measuring how well the app does its job, like marking its homework |
| **Trend** | Something going up or down over time |
| **Cluster** | A group of things that are similar to each other |
| **GitHub** | A website for storing and sharing code |

---

## 11. Questions people often ask

**❓ The app missed one of my skills. What do I do?**
Add it yourself on the Resume page. Type the skill name in the **Skills** box and press Enter. The app isn't perfect, which is why you can always fix its work.

**❓ It found a skill I don't actually have!**
Click the little **×** next to it to remove it, then click **Confirm profile** again.

**❓ My PDF won't read. It says "very little text".**
Your PDF is probably a **picture** of a page (a scan), not real text. The app can't read pictures. Copy and paste the words instead, or upload a Word file.

**❓ My score is low. Am I bad at my job?**
**No!** 💛 The score only compares words on two pages. It can't see how hard you work, how kind you are, or how quickly you learn. Use it to see **what to learn next**, not to judge yourself.

**❓ Can I add more skills to the 185 the app knows?**
Yes. Someone who's comfortable editing files can add them to `data/reference/skills_taxonomy.json`. [ARCHITECTURE.md](ARCHITECTURE.md#extending) explains how.

**❓ The left menu says "TF-IDF". What's that?**
It's the word-counting way of comparing writing ([section 10](#10-word-dictionary)). The smarter "embeddings" way is an optional extra. Its download was blocked on this computer's network, so the app uses TF-IDF, which works fine.

**❓ How do I know the app works correctly?**
Two ways:
1. **117 automatic tests** check it. Run `python -m pytest` and they should all pass.
2. An **accuracy check** marks its homework against the answer key ([EVALUATION.md](EVALUATION.md)). Remember, that check uses pretend data, so real resumes will be harder.

---

## 12. Things the app cannot do

Being honest about limits is important. The app **cannot**:

- ❌ Tell you whether you'll get a job.
- ❌ Read pictures or scanned pages.
- ❌ Understand **how good** you are at a skill. Writing "Python" once counts the same as using it every day for 5 years.
- ❌ Know about skills that aren't in its list of 185, until you add them.
- ❌ Show real job-market news using the built-in pretend data.

What it **can** do well:

- ✅ Quickly compare your resume with a job.
- ✅ Show clearly what matches and what's missing.
- ✅ Suggest what to learn first.
- ✅ Explain exactly how it worked out every number.
- ✅ Keep your resume private on your own computer.

---

*Want more detail? See the [README](../README.md), the [User Guide](USER_GUIDE.md), [How the score works](SCORING_METHOD.md), and [Privacy & Responsible Use](RESPONSIBLE_USE.md).*
