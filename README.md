# Description of Contents
Baseline_Model.ipnyb:
  A simple logistics regression model using PHMSA database to train a model to predict the likelihood that an ongoing incident will exceed $500,000 in impacts. 
  
Filtered Data.xlsx:
  An excel file with a filtered output from the PHMSA database. This cut the number of variables from several hundred to several dozen relevant ones. 
  
Model_V2_RF_and_XGB.ipnyb:
  2 attempts to refine the baseline model. Random forest and XGBoost were ran on the same data set as the simple logistics regression model. 
  
OWLET Job Performance Eval - CJK.pdf:
  A performance eval for the Gemini Gem OWLET by CJ Kelley

OWLET_perform_eval_dm221.pdf:
  Individual OWLET AI job performance evaluation by Dauletkhan Meshitbayev, including GenAI metrics, strategic redirection, professional judgment, and final decision.
  
  
RAW_DATA.xlsx:
  The unfiltered data pull from PHMSA

RCEL_506_final_PPT.pptx: 
Presentation of the data, model, and application for RCEL506. 
  
README.md: 
  This file. 

demo_cases.json:
  The setup for the streamlit app demonstration

requirements.txt:
  The versions that streamlit needs to download for popular libraries to ensure compatibility with the code

rf_bundle.joblib:
The deployment package for the trained random forest model in V2 notebook

streamlit_app.py: 
Version 1 of the streamlit app. This only includes the form view

streamlit_app2.py:
Version 2 of the streamlit app. Adds map dashboard and ability to add multiple assets



# Launching the model
Open the file and copy the URL
Go to Google Colab, choose "file" then "open notebook" then "GitHub" and paste the URL
Click Connect and Runtime-Run All

#Streamlit location: 
https://rcel506pipelinehighimpact-bbyhmtsmkgvtndu6jwu9ib.streamlit.app/

Demo version: 
https://rcel506pipelinehighimpact-qwqunkcmtqzisimgwyiwkh.streamlit.app/?demo=20260074 

#Streamlit description:
Map of the world showing all assets in company's portfolio. New assets can be added via inputting long/lat and adding a pin. 
Blue = Historical Data
Yellow = Asset Assessment
Red = Active Incident

The more opaque the dot, the higher probability that, if an incident were to occur, it would be more than $500k of impacts (aka "High Impact". 

Clicking on a pin will open the feature form. This form will dynamically update the model score for the risk that if an incident occurs, it will be High Impact. The features are in importance order. A user can dynamically update the form as information from an incident becomes available and it will update the dashboard. 



#Business Case:
There are 2 primary business cases for the streamlit app. 
1) Site risk assessment. Much of the features are known prior to any event occurring. This could be used to flag the sites that have a higher chance of being problematic in the future.
2) Incident rapid assessment. Once an incident occurs, there is limited information but companies need to know how quickly to escalate an issue and divert resources towards the problem. This lightweight app lets an operator start filling it out with information minutes after an incident occurs and dynamically update it as more information becomes available. 
