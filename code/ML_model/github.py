from data_source import DataSource
import aiohttp
import asyncio
import pandas as pd

class Github(DataSource):
    
    urls=["https://api.github.com/users?per_page=100","https://api.github.com/users?since=135&per_page=100"]
    

    @classmethod
    async def fetch_url(cls,session,url):
        try:
            async with session.get(url,timeout=10) as response:
                if(response.status==200):
                    return await response.json()
                else:
                    print(f"Bad response error :{response.status}")
                    return None
        except Exception as e:
            print(f"Probelm in fetching the data: {e}")



    @classmethod
    async def get_data(cls):
        users=[]
        task=[]
        async with aiohttp.ClientSession() as session:
            for url in cls.urls:
                task.append(asyncio.create_task(cls.fetch_url(session,url)))
            result=await asyncio.gather(*task)
            print(result)
        # return response

        if(result):
            for user_result in result:
                users.extend(user_result)
        
        df=pd.DataFrame(users)
        df.to_csv("githubData.csv",index=False)
        print(df)
        return result


asyncio.run(Github.get_data())









                