import pandas as pd
import asyncio
import aiohttp
from data_source import DataSource



class Github(DataSource): 
    
    urls=["https://api.github.com/users?since=135&per_page=100","https://api.github.com/users?since=237&per_page=100"]

    @classmethod
    async def fetch_url(cls, session, url):
        try:
            async with session.get(url, timeout=10) as response:
                if response.status == 200:
                    return await response.json()
                else:
                    print(f"Bad response from {url}: {response.status}")
                    return None
        except Exception as e:
            print(f"Problem fetching data from {url}: {e}")
            return None

    @classmethod
    async def get_data(cls):
        tasks = []
        
        
        async with aiohttp.ClientSession() as session:
            
            for url in cls.urls:
                tasks.append(asyncio.create_task(cls.fetch_url(session, url)))
            user_results = await asyncio.gather(*tasks, return_exceptions=True)
            
            all_users = []
            repo_urls = []
            for page_result in user_results:
                if isinstance(page_result, list):
                    all_users.extend(page_result)
                    for user in page_result:
                        if 'repos_url' in user:
                            repo_urls.append(user['repos_url'])
                                        
            repo_tasks = []
            for repo_url in repo_urls:
                repo_tasks.append(asyncio.create_task(cls.fetch_url(session, repo_url)))

            repo_results = await asyncio.gather(*repo_tasks, return_exceptions=True)
            
            all_repos = []
            for repo_list in repo_results:
                if isinstance(repo_list, list):
                    all_repos.extend(repo_list)
        
        repos_df = pd.DataFrame(all_repos)
        
        if not repos_df.empty:
            repos_df.to_csv("new_repo_data.csv", index=False)
        
        return repos_df

asyncio.run(Github.get_data())