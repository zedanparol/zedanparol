# Zedan's GitHub projects, explained

Six projects, each with screenshots, what it is, how to use it and what it gives you. PropIntel UAE and private repositories are not included.

Screenshots were taken on 7 Dec 2026 from the live sites, or from the app running on my side where there is no site.

## PharmaShield GCC

*Next.js · TypeScript · University prototype · Demonstration data*

A decision-support workspace that helps a hospital buying group choose and split orders of a cancer drug (Carboplatin injection) across suppliers, while watching shortage and supply-chain risk.

![PharmaShield executive overview](img/pharma-dashboard.jpg)  
Executive overview: headline answer, six key numbers, a supply-network map and priority shortage alerts.

![PharmaShield crisis simulator](img/pharma-simulator.jpg)  
Crisis simulator: switch between Normal, Hormuz Crisis and Cost Focus modes and see how the ranking changes.

![PharmaShield supplier intelligence](img/pharma-suppliers.jpg)  
Supplier intelligence: scorecard with a score for each manufacturer.

![PharmaShield shortage intelligence](img/pharma-shortages.jpg)  
Shortage intelligence: severity levels, alert monitor and trend.

#### What it does

- Scores ten manufacturers on five risk dimensions and ranks them with TOPSIS, a standard multi-criteria method.
- Proposes how to split 10,000 vials a month across suppliers, with a cap on any single supplier.
- Tracks shortage alerts and shows the Gulf supply routes at risk.
- Keeps an approval queue and audit log for every change.

#### How to use it

1. Open the site and press **Continue with demo account**.
2. Read the Overview for the current answer and alerts.
3. Open **Crisis Simulator** and switch modes to see a disruption's effect.
4. Open **Order Allocation** to see the suggested split and its cost.
5. Use **Audit Trail** to approve or reject changes.

#### Why it helps

- Shows why a supplier ranks where it does, not just a number.
- Lets a buyer test a Gulf shipping crisis before it happens.
- Makes a dual-source plan visible, so a single failure does not stop supply.
- Records who approved what.

> **Note.** All figures are demonstration data, labelled as such on screen. There is no backend and no real sign-in yet. The project says it is not for clinical or procurement use.

[Live site](https://zedanparol.github.io/pharmashield-gcc/) · [Code](https://github.com/zedanparol/pharmashield-gcc)

## Heart disease prediction dashboard

*Python · Streamlit · scikit-learn · Plotly*

An interactive dashboard that explores a heart-disease patient dataset, trains two models and estimates a new patient's risk from their details.

![Heart dashboard overview](img/heart-overview.jpg)  
Overview tab, with the filters on the left.

![Exploratory analysis](img/heart-explore.jpg)  
Exploratory analysis: charts of how each measurement relates to disease.

![Model and metrics](img/heart-model.jpg)  
Model and metrics: accuracy 85.2%, recall 91.7%, AUC 0.899, with confusion matrix and ROC curve.

![Interactive prediction](img/heart-predict.jpg)  
Interactive prediction: enter a patient's details and press Generate Prediction.

#### What it does

- Filters the data by age, sex, chest-pain type, heart rate, cholesterol and blood pressure.
- Draws distributions, correlations, a funnel of risk stages and feature importance.
- Trains Logistic Regression and Random Forest and reports accuracy, precision, recall, specificity, F1 and AUC.
- Scores a single patient and groups the risk as Low, Moderate or High.

#### How to use it

1. Open the site (the first load takes about a minute).
2. Narrow the data with the left-hand filters, then press Apply Filters.
3. Browse the Overview and Exploratory tabs.
4. Pick a model, then read Model & Metrics.
5. In Interactive Prediction, fill in the patient and press Generate Prediction.

#### Why it helps

- A clear teaching and presentation piece for how a medical model is built and judged.
- The recall figure matters most here: it is the share of sick patients the model catches.
- Needs no install for a viewer.

> **Note.** Learning and presentation tool, not medical advice. The metrics come from a small test group of 54 patients, so treat them as indicative. The page footer still has a placeholder contact email.

[Live site](https://zedanparol.github.io/Heart-Disease-Predictions/) · [Code](https://github.com/zedanparol/Heart-Disease-Predictions)

## Bank customer churn: MLOps pipeline

*Python · XGBoost · GitHub Actions · MLflow · Hugging Face*

An automated pipeline that prepares bank customer data, trains a churn model and publishes a small app for bank staff to check whether a customer is likely to leave.

![Churn prediction app](img/churn.jpg)  
The staff tool: enter a customer's details, press Predict, get a churn probability (29.4%, "Unlikely to churn" for this example).

#### What it does

- On every push to main, four automated jobs run: register the dataset, split it 80/20, train with a grid search, and deploy the app.
- Experiments are tracked with MLflow.
- The model favours recall with a 0.45 threshold, because missing a leaving customer costs more than an extra retention call.

#### How to use it

1. Open the app and wait for it to load (about a minute).
2. Enter credit score, country, age, products, tenure, balance, salary and activity.
3. Press **Predict** and read the probability and the plain-language verdict.
4. To run the pipeline yourself, add the Hugging Face token as a repository secret and push to main.

#### Why it helps

- Shows the whole path from data to a working product, which is the point of MLOps.
- Retraining and publishing need no manual steps.
- Helps a retention team decide whom to call first.

> **Note.** The original Hugging Face Space is paused, so this web version runs a copy of the model retrained from the repository data. Its test results: accuracy 70%, recall 79%, precision 39%. It catches most leavers but flags many who would have stayed.

[Live app](https://zedanparol.github.io/MLOps/) · [Code](https://github.com/zedanparol/MLOps)

## Veracite

*Next.js 16 · React Three Fiber · Team 7 · SP Jain AI Club Hackathon 2026 · Fork of krish2105/veracite*

A research assistant that cannot invent a reference. AI agents may only cite records fetched from public registries, and plain code checks every reference twice.

![Veracite reference X-ray](img/veracite-input.jpg)  
Reference X-ray: paste up to 30 references in any style.

![Veracite results](img/veracite-results.jpg)  
Result on the built-in test list: 8 checked in 3 seconds. 3 verified, 1 needs a fix, 2 mismatch, 1 retracted, 1 not found.

#### What it does

- Checks each reference against Crossref, OpenAlex and arXiv and compares DOI, title, authors, year and journal field by field.
- Labels every sentence as Verified, Reported (not checked), AI reasoning or Not found.
- Exports an APA 7 list, an AI-use statement from the logs, and a certificate a professor can re-verify by QR code.

#### How to use it

1. Open the **X-ray** page.
2. Paste your references, or press **Load test list** to try the built-in set that includes deliberate fakes.
3. Press **X-ray** and read each result.
4. Add the good ones to your list and copy APA 7 and the AI-use statement.

#### Why it helps

- Catches made-up or wrong citations before a marker does, including retracted papers.
- Gives students a record of exactly how AI was used.
- Keeps the person in charge: they approve the plan, sources and claims.

> **Note.** This is a team project built with Krishna Mathur and Avighna Gavhane. This copy is a fork, so the main code lives in the original repository.

[Live site](https://veracite.vercel.app/xray) · [Code](https://github.com/zedanparol/veracite)

## Zedan's portfolio

*Next.js · Tailwind · Scroll-driven animation · Hosted on Vercel*

Your personal website: a cinematic scroll intro followed by About, Projects, Education, Experience, Skills and Contact.

![Portfolio hero](img/portfolio.jpg)  
The opening screen: Zedan's name over a full-frame portrait, with the menu along the top.

#### What it does

- Presents you as an AI engineer and student, with a Master's in AI in Business at SP Jain, Dubai.
- Lists two projects, your education and Zedan's FP&A experience at Kosmic Arcade.
- Links to LinkedIn and a "Let's Talk" contact button.

#### How to use it

1. Send the link in applications and on your CV.
2. Scroll down; the intro animates as you go.
3. Use the top menu to jump to a section.

#### Why it helps

- A memorable first impression for recruiters.
- Claims and projects are in one shareable place.

> **Note.** The Projects section lists only two items and says the heart-disease model reaches 99.7% accuracy. The dashboard itself reports 85.2%. Worth correcting one of them before recruiters compare.

[Live site](https://zedans-portfolio.vercel.app) · [Code](https://github.com/zedanparol/zedans-portfolio)

## LULU executive dashboard

*Python · Streamlit · Plotly · Fork of TanishkVerma1's repository*

A retail dashboard for Lulu UAE sales data that turns 2,000 transactions into charts, each followed by a suggested business action.

![LULU executive dashboard](img/lulu.jpg)  
Totals of AED 1.15M revenue, 574 average order, 6,163 units; revenue by department and category; monthly trend.

#### What it does

- Shows revenue, average order value, units and repeat-customer rate.
- Breaks revenue down by department, category, city, gender and age group, with a monthly trend.
- Nine filters in the sidebar, such as city, brand, channel and store format.
- Under each chart, a "Business outcome idea" in a yellow box, for example: Electronics is 37.6% of revenue, so focus stock and promotions there.

#### How to use it

1. Install the requirements and run `streamlit run app.py` in the v4 folder.
2. Use the filters on the left.
3. Read each chart and its outcome idea.

#### Why it helps

- Executives see the action next to the number.
- Seasonality and best sellers guide stock and staffing.

> **Note.** This is a fork of someone else's project, with four versions in one repository, and it has no website. The outcome-idea boxes show stray asterisks (\*\*) because of a text-formatting slip in the original.

[Code](https://github.com/zedanparol/LULU_dashboard)

## Things worth fixing

#### Numbers

- Portfolio says 99.7% for the heart model; the app shows 85.2%.

#### Placeholders

- Heart app footer: `research@hospital.edu` and "Medical Data Science Team".

#### Missing

- AI-Capital-Budgeting is gone from your account.
- LULU has no website.
- Your Hugging Face churn Space is paused.
