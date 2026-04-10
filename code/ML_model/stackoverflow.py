
from data_source import DataSource
import aiohttp  
import asyncio
import pandas as pd
class Stackoverflow(DataSource):


    urls = [f'https://api.stackexchange.com/2.3/users?page={i}&order=desc&sort=reputation&site=stackoverflow' for i in range(1, 10) ]
     
    def __init__(self):
        pass
    

    
    @classmethod
    def split_urls(cls,chunk_size):
        split_urls=[cls.urls[i:i+chunk_size] for i in range(0,len(cls.urls),chunk_size)]
        return split_urls

    @classmethod
    async def fetch_url(cls,session,url):#for fetching each url with safe handling
        try:
            async with session.get(url,timeout=10) as response:
                if response.status==200:
                    return await response.json()
                else:
                    print(f"Error fetching {url}: {response.status}")
                    return None
            
        except Exception as e:
            print(f"Error fetching {url}: {e}")
            return None

        
    @classmethod
    async def get_data(cls):

        async with aiohttp.ClientSession() as session:
            tasks=[] #list of tasks for the urls in json format

            for url_chunk in cls.split_urls(5):
                for url in url_chunk:
                    # tasks.append(asyncio.create_task(session.get(url)))
                    tasks.append(asyncio.create_task(cls.fetch_url(session, url)))


            print("tasks",tasks)

            results=await asyncio.gather(*tasks,return_exceptions=True) #here each task contains the python dictionary of the api 
                                                                        # data that is being converted from json to python dictionay and waits for all the task to finished to gather data 
            # print(results)

            # return result

            users=[]
            for result in results:
                if(result in results):
                    users.extend(result['items'])
            df=pd.DataFrame(users)
            df.to_csv('stackoverflow_data.csv',index=False)
            print(df)
            return result


# instance=data_collect()
asyncio.run(Stackoverflow.get_data())













