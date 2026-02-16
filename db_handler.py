"""database methods for MySQL"""
import asyncio
import logging
import mysql.connector
from mysql.connector.aio import connect
from flask import jsonify
import datetime
import pandas as pd

from config import DB_NAME, DB_HOST, DB_PORT, DB_USER, DB_PASSWORD
from config import OUTPUT_FILE

from openpyxl import load_workbook
from openpyxl.utils import get_column_letter

logger = logging.getLogger(__name__)


async def get_data_from_db(device_id: int,
                           parameter_type: str,
                           db_host: str = DB_HOST,
                           db_port: int = DB_PORT,
                           db_user: str = DB_USER,
                           db_password: str = DB_PASSWORD,
                           db_name: str = DB_NAME) -> list:
    """Function to call stored procedure from MySQL to get data
    by device number and type of parameter (temperature or level
    Example: CALL GetDeviceData(1, 'level')
    returns list such as:
    [(datetime.datetime(2025, 10, 31, 10, 30), -166.0), (datetime.datetime(2025, 10, 31, 10, 35), -166.0), ...

    For ChartJS plots"""
    results = []
    try:
        async with await connect(host=db_host, port=db_port, user=db_user, password=db_password) as cnx:
            async with await cnx.cursor() as cur:
                # Execute a non-blocking query
                await cur.execute(f"USE {db_name};")
                await cur.execute("CALL GetDeviceData(%s, %s)", (device_id, parameter_type))

                # Retrieve the results of the query asynchronously
                results = await cur.fetchall()

                logger.info(f'Successfully retrieved data for chart, device_id={device_id},parameter={parameter_type}')

    except Exception as e:
        logger.error(f'An error occured during getting data for chart {type(e)}, {e}. '
                     f'device_id={device_id},parameter={parameter_type}')

    return results


def export_by_date_to_df(device_id: int,
                         start_date: str,
                         end_date: str,
                         db_host: str = DB_HOST,
                         db_port: int = DB_PORT,
                         db_user: str = DB_USER,
                         db_password: str = DB_PASSWORD,
                         db_name: str = DB_NAME) -> pd.DataFrame:
    """"Export data from database cryobase (table cryo) and create pandas dataframe for excel file"""
    df = pd.DataFrame()
    try:
        with mysql.connector.connect(host=db_host, port=db_port, user=db_user, password=db_password) as connection:
            with connection.cursor() as cur:
                cur.execute(f"USE {db_name};")
                cur.execute("CALL DataForExport(%s, %s, %s)", (device_id, start_date, end_date))
                # cur.execute(f"""CALL DataForExport({device_id},'{start_date}', '{end_date}');""")

                # Fetch all results
                rows = cur.fetchall()

                # Get column names for DataFrame clarity
                column_names = [i[0] for i in cur.description]

                # Create a Pandas DataFrame
                df = pd.DataFrame(rows, columns=column_names)

                logger.info(f'Call stored procedure DataFromExport, create pandas dataframe successfully.'
                            f'device_id={device_id}, start_date={start_date}, end_date={end_date}')
    except Exception as e:
        logger.error(f'An error occured during export data to dataframe. {type(e)} {e}')

    return df


def df_to_excel(df: pd.DataFrame, file: str) -> None:
    """
       Saves a pandas DataFrame to an Excel file (.xlsx) and automatically adjusts column widths
       to fit the content.

       Parameters:
       ----------
       df : pd.DataFrame
           The DataFrame to be saved.
       file : str
           The file path (should end with .xlsx) where the Excel file will be saved.
       """

    # DataFrame to Excel
    df.to_excel(file, index=False, engine='openpyxl')

    # Open file with openpyxl to adjust column width
    workbook = load_workbook(file)
    worksheet = workbook.active

    # Auto width
    for column in worksheet.columns:
        max_length = 0
        column_letter = get_column_letter(column[0].column)

        for cell in column:
            try:
                if len(str(cell.value)) > max_length:
                    max_length = len(str(cell.value))
            except:
                pass

        # set width with a little gap
        adjusted_width = min(max_length + 2, 50)  # limit for width
        worksheet.column_dimensions[column_letter].width = adjusted_width

    workbook.save(file)
    logger.info('Excel file was succesfully created')


def dt_reformat(received_data: list) -> list[dict]:
    """datetime and parameter data reformat for ChartJS"""
    return [
        {
            "dt": dt.strftime("%Y-%m-%dT%H:%M:%S"),  # guarantied ISO format: 2025-11-01T02:30:00
            "value": float(value)
        }
        for dt, value in received_data
    ]


if __name__ == '__main__':
    res = export_by_date_to_df(1, '2025-10-30', '2025-11-01')
    print(res)
    # df_to_excel(df=res, file=OUTPUT_FILE)
    # s = asyncio.run(get_data_from_db(device_id=1,
    #                                  parameter_type="temperature"))
    # result = dt_reformat(s)
    # print(result)
