import pickle
import pandas as pd
from sklearn.preprocessing import StandardScaler



with open ('//home//lenovo//Desktop//bdp-apr25-exam-bdp_apr25_group2//code//model.pkl','rb') as file:
    model,scalar= pickle.load(file)
new_data_df = pd.read_csv('//home//lenovo//Desktop//bdp-apr25-exam-bdp_apr25_group2//code//new_data_with_consistent_emails.csv')




X_new = new_data_df[['forks_yeojohnson', 'followers_yeoJohonson', 'size_yeojohnson', 'watchers_count_yeojohnson']]

X_new_scaled = scalar.transform(X_new)

predictions = model.predict(X_new_scaled)

new_data_df['predicted_cluster'] = predictions



cluster_0_df = new_data_df[new_data_df["predicted_cluster"] == 0][["owner_login", "email", "name"]]
# print(cluster_0_df)

cluster0_repo_counts= cluster_0_df.groupby("owner_login").size().reset_index(name="repo_count_cluster_0").sort_values(by='repo_count_cluster_0',ascending=False)



top5_candidates = cluster0_repo_counts.head(5)
# print(top5_candidates)

top5_with_emails = pd.merge(
    top5_candidates,
    new_data_df[["owner_login", "email"]].drop_duplicates(),
    on="owner_login",
    how="left"
)

print(top5_with_emails)

