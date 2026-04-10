from data_source import DataSource
import asyncio
import aiohttp
import pandas as pd



gt

headers = {
        agt
}

class Github_followers(DataSource):
    # urls=["https://api.github.com/users?per_page=100","https://api.github.com/users?since=135&per_page=100"]
    urls=['https://api.github.com/users?since=135&per_page=100','https://api.github.com/users?since=237&per_page=100']
    
    @classmethod
    #fetching data safely with handling the errors
    async def fetch_data(cls, session, url):
        try:
            async with session.get(url,headers=headers) as response:
                if(response.status==200):
                    return await response.json()
                else:
                    print(f"Error fetching {url}:{response.status}")
        except Exception as e:
            print(f"Error fetching {url}: {e}")
            return None
    
    @classmethod
    async def get_data(cls):
        async with aiohttp.ClientSession() as session:
            user_tasks=[]# all the user's task stored here 
            user_urls=[] #contains all the user's link : https://api.github.com/users/mojombo, https://api.github.com/users/defunkt
            for url in cls.urls:
                user_tasks.append(asyncio.create_task(cls.fetch_data(session,url)))
            
            result = await asyncio.gather(*user_tasks)
            
            user_data=[]#all the user content stored here which also contains the public_repos,followers_count,received_events_url,organizations_url---> so all the information is present here
            if result:
                for user_result in result:
                    user_data.extend(user_result)
                    for user in user_result:
                        if 'url' in user:
                            user_urls.append(user['url'])
            # print(f"this is user url content{user_urls} ")
            # print(f"this is user data content{user_data}")
            followers_tasks = [] #all the task stored to fetch the 'url' of the each user
            for url in user_urls:
                followers_tasks.append(asyncio.create_task(cls.fetch_data(session,url)))

            followers_result = await asyncio.gather(*followers_tasks)
            #followers_result contains all the values fetched from the 'url' api e.g->id,type,created_at,followers,public_repos


            followers_data=[] #now here the data from 'user' api is stored and now followers count can be accessed directly and containes required infomation present in the users api
            if followers_result:
                for user_details in followers_result:
                    if user_details and 'followers' in user_details:
                        followers_data.append({   #we are using here append instead of extend becz append only works for the iterable objects like list,tuples,string but we have here is dictionary which is not iterable and append just put the current key value to the end of the previous key-value without merging into a single list like extend does.
                            'login': user_details.get('login'),
                            'followers_count': user_details.get('followers'),
                            "public_repos":user_details.get('public_repos')
                        })
            
            print(f"this is followers_data {followers_result}")
            followers_df = pd.DataFrame(followers_data)
            followers_df.to_csv("followers_url.csv", index=False)
            
            return followers_data

asyncio.run(Github_followers.get_data())