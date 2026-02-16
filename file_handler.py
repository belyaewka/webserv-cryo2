import logging
import aiofiles
import asyncio

logger = logging.getLogger(__name__)


async def param_list_from_file(file: str) -> list:
    """return strings with data from cryo storages for Flask"""
    result_list = []
    try:
        async with aiofiles.open(file, mode='r', encoding='utf-8') as datafile:
            async for line in datafile:
                result_list.append(line)

            logger.info(f"File {file} read successfully")

    except Exception as e:
        logger.error(f'Error occured during getting data from file {file}, {e}')

    return result_list

if __name__ == '__main__':
    res = asyncio.run(param_list_from_file('cryofile'))
    print(res)
