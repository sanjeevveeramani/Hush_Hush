from sklearn.preprocessing import StandardScaler
import pandas as pd
# import matplotlib.pyplot as plt
from sklearn.metrics import silhouette_score

from sklearn.cluster import KMeans
# import seaborn as sns

df=pd.read_csv('//home//lenovo//Desktop//bdp-apr25-exam-bdp_apr25_group2//code//github_data_set//Clustered_data_.csv')


other_column=['followers_yeoJohonson','forks_yeojohnson','size_yeojohnson','watchers_count_yeojohnson']
language_columns = [col for col in df.columns if col.startswith('language_')]
scaled_columns=other_column
X_scaled=StandardScaler().fit_transform(df[scaled_columns])

model=KMeans(n_clusters=2,random_state=50,n_init=10)

# model=DBSCAN(n_jobs=2)

cluster_data=model.fit_predict(X_scaled)


silhouette_avg = silhouette_score(X_scaled, cluster_data)
print(silhouette_avg)## with n_cluster =7 has the closest to 1 value if increaseing it is coming in negative values


#---------------with removing language columns--------------------->>>>>

# cluster 2 ->>0.32164


#---------------------------with langugage column--------------------->>>>>>>>>>>>>
# Cluster 5->0.118
#Cluster 7 -> 0.11927
# cluster 10->0.149

df['cluster_labeled']=model.labels_

# print(df.head())


#For cluster 0
cluster_0_df = df[df['cluster_data'] == 0]
mean_values = cluster_0_df[scaled_columns].mean()
print("Mean values for Cluster 0:")
print(mean_values)


#For Cluster 1
cluster_1_df = df[df['cluster_data'] == 1]
mean_values = cluster_1_df[scaled_columns].mean()
print("Mean values for Cluster 1:")
print(mean_values)




###Checking the heatmap between features except the languages

# heat_column=language_columns+other_column
correlation_matrix=df[heat_column].corr()
plt.figure(figsize=(50, 48))
sns.heatmap(correlation_matrix, annot=True, cmap='coolwarm', fmt=".2f")
plt.title('Feature Correlation Heatmap')
plt.tight_layout()
plt.show()



#Removing Language Column
df=df.drop(columns=df[language_columns],axis=1)



df.to_csv('Clustered_data_for_classfication.csv',index=False)