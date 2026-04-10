from sklearn.model_selection import train_test_split
import pandas as pd
import numpy as np
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, confusion_matrix, classification_report
import pickle


df=pd.read_csv('//home//lenovo//Desktop//bdp-apr25-exam-bdp_apr25_group2//code//github_data_set//Clustered_data_for_classfication.csv')

X = df[['forks_yeojohnson', 'followers_yeoJohonson', 'size_yeojohnson', 'watchers_count_yeojohnson']]

y = df['cluster_data']

X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)

scaler=StandardScaler()
X_train=scaler.fit_transform(X_train)
X_test=scaler.transform(X_test)

model = LogisticRegression(random_state=42)
model.fit(X_train, y_train)


y_pred=model.predict(X_test)
print("Accuracy Score:", accuracy_score(y_test, y_pred))
print("\nConfusion Matrix:\n", confusion_matrix(y_test, y_pred))
print("\nClassification Report:\n", classification_report(y_test, y_pred))


with open("model.pkl", "wb") as file:
    pickle.dump((model, scaler), file)