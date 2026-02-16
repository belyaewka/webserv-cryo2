from flask import Flask
from flask import render_template, request, jsonify, send_file, after_this_request
import logging
from config import WEB_SERVER, PORT, LOGFILE, DATAFILE, EXPORT_FILENAME_PREFIX
from file_handler import param_list_from_file
from db_handler import get_data_from_db, dt_reformat, export_by_date_to_df, df_to_excel

import os
import tempfile

# logging configuration
logging.basicConfig(filename=LOGFILE,
                    format='%(asctime)s '
                           'LOGGER=%(name)s '
                           'MODULE=%(module)s.py '
                           'FUNC=%(funcName)s'
                           ' %(levelname)s '
                           '%(message)s',
                    datefmt='%d-%m-%Y %H:%M:%S',
                    level='DEBUG',
                    encoding='utf8')

logger = logging.getLogger('web')

app = Flask(__name__)


@app.route("/", methods=['GET'])
async def base():
    data_list = ["There was an error occured, ", 'please contact Cryopal service']
    try:
        data_list = await param_list_from_file(file=DATAFILE)
        logger.info(f'Successfully read the file {DATAFILE} for base.html')

    except Exception as e:
        logger.error(f'Cannot read the datafile {DATAFILE}, error={e}')

    return render_template('base.html', title='CRYOPAL WEB SERVER', menu=data_list)


@app.route('/charts', methods=['GET', 'POST'])
async def graph():
    if request.method == 'POST':

        # receive data from form
        device_num = int(request.form['device_number'])
        param_type = request.form['parameter_type']

        # connect to DB and call stored procedure
        try:
            # connect to DB and call stored procedure
            received_data = await get_data_from_db(device_id=device_num,
                                                   parameter_type=param_type)

            # datetime reformat for Chart.js to ISO-format: YYYY-MM-DDTHH:MM:SS
            data = dt_reformat(received_data)

            logger.info('Successfully prepared data for chart view')

            result = jsonify(data)

            return result

        except Exception as e:
            logger.error(f'Cannot get data from db for chart view, error={e}')
            return jsonify({'error': str(e)})

    # For GET-request return HTML template
    return render_template('charts.html')


@app.route('/export', methods=['GET', 'POST'])
async def export():

    if request.method == 'GET':
        return render_template('export.html')

    # POST
    try:
        # getting parameters from front-end
        device_id_str = request.form.get('device_id')
        start_date = request.form.get('start_date')
        end_date = request.form.get('end_date')

        if not device_id_str or not start_date or not end_date:
            return "Missing required fields: device_id, start_date, end_date", 400

        try:
            device_id = int(device_id_str)
        except ValueError:
            return "Invalid device_id: must be an integer", 400

        # getting data from db
        df = export_by_date_to_df(
            device_id=device_id,
            start_date=start_date,
            end_date=end_date
        )

        if df.empty:
            return "No data found for the selected device and date range", 404

        # create Excel file in temporary storage
        with tempfile.NamedTemporaryFile(delete=False, suffix='.xlsx') as tmp:
            tmp_path = tmp.name

        df_to_excel(df, tmp_path)

        # make full filename
        filename = f"{EXPORT_FILENAME_PREFIX}_{device_id}_{start_date}_to_{end_date}.xlsx"

        @after_this_request
        def remove_file(response):
            try:
                os.remove(tmp_path)
            except Exception:
                pass
            return response

        return send_file(
            tmp_path,
            as_attachment=True,
            download_name=filename,
            mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
        )

    except Exception as e:
        # logging errors
        logger.error(f"Export failed: {type(e)}, {str(e)}")
        return f"Export failed: {str(e)}", 500


if __name__ == '__main__':
    app.run(debug=True, host=WEB_SERVER, port=PORT)
