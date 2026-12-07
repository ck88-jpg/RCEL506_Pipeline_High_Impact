# RCEL506_Pipeline_High_Impact
Predicts the likelihood that a pipeline incident will be >500k USD  

#Launching the model
Open the file and copy the URL
Go to Google Colab, choose "file" then "open notebook" then "GitHub" and paste the URL
Click Connect and Runtime-Run All

#Streamlit location: 
https://rcel506pipelinehighimpact-bbyhmtsmkgvtndu6jwu9ib.streamlit.app/

#Streamlit description:
Live fillable form that uses the RF model from the V2 file to show the likelihood score of an event costing more than $500k dynamically as you fill the form. The form is ordered in feature importance order. 
Demo mode: add ?demo=20260074  to the URL


#Business Case:
There are 2 primary business cases for the streamlit app. 
1) Site risk assessment. Much of the features are known prior to any event occurring. This could be used to flag the sites that have a higher chance of being problematic in the future.
2) Incident rapid assessment. Once an incident occurs, there is limited information but companies need to know how quickly to escalate an issue and divert resources towards the problem. This lightweight app lets an operator start filling it out with information minutes after an incident occurs and dynamically update it as more information becomes available. 
