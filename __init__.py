import pandas as pd
import json
import sys
import os
import configparser
import ast
import re
import requests


def request(method, url, timeout=None, **kwargs):
    DEFAULT_CONNECT_TIMEOUT = 30
    DEFAULT_READ_TIMEOUT = 300
    GET_READ_TIMEOUT = 60

    if timeout is None:
        timeout = GetParams("timeout_opcional")
    if timeout in (None, ""):
        timeout = (DEFAULT_CONNECT_TIMEOUT,
                   GET_READ_TIMEOUT if method.upper() == "GET" else DEFAULT_READ_TIMEOUT)
    elif isinstance(timeout, str):
        timeout = float(timeout)
    if isinstance(timeout, (int, float)):
        timeout = (timeout, timeout)

    try:
        return requests.request(method, url, timeout=timeout, **kwargs)
    except requests.exceptions.ConnectTimeout:
        raise Exception(f"Could not connect within {timeout[0]:g} seconds.")
    except requests.exceptions.ReadTimeout:
        raise Exception(f"Server did not respond within {timeout[1]:g} seconds.")
    except requests.exceptions.ConnectionError as error:
        raise Exception(f"Connection error: {error}")

tmp_global_obj = tmp_global_obj # type: ignore
GetParams = GetParams # type: ignore
SetVar = SetVar # type: ignore
PrintException = PrintException # type: ignore


base_path = tmp_global_obj["basepath"]
cur_path = base_path + 'modules' + os.sep + 'Orchestrator_Framework' + os.sep + 'libs' + os.sep
if cur_path not in sys.path:
    sys.path.append(cur_path)

from configurationObject import ConfigObject # type: ignore
from orchestator import OrchestatorCommon # type: ignore

global configFormObject
global instance_key_ini

module = GetParams('module')
timeout_opcional = GetParams("timeout_opcional")

if "configFormObject" in globals():
    configFormObject.timeout_opcional = timeout_opcional

def _first_param(*names):
    for name in names:
        value = GetParams(name)
        if value not in (None, ""):
            return value
    return None

def get_process_and_instance_id(process_token, instance_key):
    if not process_token:
        if instance_key:
            raise Exception("An instance cannot be specified without a process")
        return 0, 0
    response = configFormObject.post('/api/process/' + process_token)
    if response.status_code != 200:
        raise Exception(configFormObject.response_error(response))
    process = response.json()['data']
    if not instance_key:
        return process['id'], 0
    for instance in process.get('instances', []):
        if instance.get('key') == instance_key:
            return process['id'], instance['id']
    raise Exception("The specified instance does not belong to the process")

def get_user_mails(user_mails):
    mail_pattern = r'[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,}'
    if not user_mails:
        return []
    if isinstance(user_mails, str):
        text = user_mails.strip()
        if not (text.startswith("[") and text.endswith("]")):
            raise Exception(
                "Invalid users format. Use [user1@company.com, user2@company.com]"
            )
        if "'" in text or '"' in text:
            raise Exception(
                "Invalid users format. User mails must not use quotes"
            )
        if not text[1:-1].strip():
            raise Exception(
                "Invalid users format. Enter at least one user mail between brackets"
            )
        mails = [mail.strip() for mail in text[1:-1].split(",")]
    else:
        mails = user_mails if isinstance(user_mails, (list, tuple)) else [user_mails]

    mails = [str(mail).strip().replace("\\@", "@") for mail in mails]
    for mail in mails:
        if not re.fullmatch(mail_pattern, mail):
            raise Exception("Invalid user mail: '" + mail + "'")
    return mails

def validate_asset_name(name, required):
    if not name:
        if required:
            raise Exception("Asset name is required")
        return
    if not re.fullmatch(r'[A-Za-z0-9]+', name):
        raise Exception(
            "Asset name must contain only letters and numbers (A-Z, a-z, 0-9): " + name
        )
    if len(name) < 3:
        raise Exception("Asset name must have at least 3 characters")

def asset_payload_or_raise(response, result_var, default_message):
    if response.status_code != 200:
        raise Exception(configFormObject.response_error(response))
    payload = configFormObject.response_payload(response)
    if result_var:
        SetVar(result_var, payload)
    if not isinstance(payload, dict):
        raise Exception(default_message)
    if payload.get('success') is not True:
        raise Exception(payload.get('message', default_message))
    return payload

def get_process_and_instance_keys(process_id, instance_id):
    if not process_id:
        if instance_id:
            raise Exception("A global Asset cannot have an instance")
        return None, None
    response = configFormObject.post('/api/process/list')
    if response.status_code != 200:
        raise Exception(configFormObject.response_error(response))
    for process in response.json().get('data', []):
        if process.get('id') == process_id:
            if not instance_id:
                return process.get('token'), None
            for instance in process.get('instances', []):
                if instance.get('id') == instance_id:
                    return process.get('token'), instance.get('key')
            raise Exception("The Asset instance does not belong to the process")
    raise Exception("The process associated with the Asset was not found")

if module in ('Login', 'loginNOC'):
    iframe = GetParams("iframe")
    if isinstance(iframe, str):
        iframe = iframe.strip()
        if iframe:
            try:
                iframe = json.loads(iframe)
            except (ValueError, TypeError, AttributeError):
                try:
                    iframe = ast.literal_eval(iframe)
                except (ValueError, SyntaxError, TypeError):
                    iframe = {}
        else:
            iframe = {}
    elif iframe is None:
        iframe = {}
    elif not isinstance(iframe, dict):
        try:
            iframe = dict(iframe)
        except (ValueError, TypeError):
            iframe = {}

    server_ = GetParams("server_url")
    if server_ is None:
        server_ = ""
    if isinstance(server_, str):
        server_ = server_.strip()
        if server_.startswith("[") and "](" in server_ and server_.endswith(")"):
            server_ = server_[server_.find("](") + 2:-1].strip()
        if server_:
            server_ = server_.rstrip("/") + "/"

    var_ = GetParams('result') or GetParams('var_')
    username = (
        GetParams("user") or GetParams("email") or
        iframe.get("user") or iframe.get("email") or ""
    )
    password = GetParams("password") or iframe.get("password") or ""
    api_key = (
        GetParams("apikey") or GetParams("apiKey") or GetParams("api_key") or
        iframe.get("apikey") or iframe.get("apiKey") or iframe.get("api_key") or
        GetParams("iframe.apikey") or GetParams("iframe_apikey") or
        GetParams("commands.apikey") or GetParams("commands_apikey") or ""
    )
    path = (
        GetParams("path_ini") or GetParams("ruta_") or
        iframe.get("path_ini") or iframe.get("ruta_") or ""
    )
    if isinstance(username, str):
        username = username.strip()
    if isinstance(password, str):
        password = password.strip()
    if isinstance(api_key, str):
        api_key = api_key.strip()
    if isinstance(path, str):
        path = path.strip()
    ignore_ssl = GetParams("ignore_ssl")
    if ignore_ssl is None:
        ignore_ssl = iframe.get("ignore_ssl", False)
    if isinstance(ignore_ssl, str):
        ignore_ssl = ignore_ssl.lower() == "true"
    verify_ssl = not ignore_ssl
    instance_key_ini = None
    try:
        if path:
            ini_config = configparser.ConfigParser()
            if not ini_config.read(path):
                raise Exception("Could not read the noc.ini file: " + path)
            instance_key_ini = ini_config.get('USER', 'key', fallback=None)
        if not ((username and password) or api_key or path):
            raise Exception("Please provide an API Key, credentials, or a noc.ini file")
        orchestrator_service = OrchestatorCommon(
            server=server_, user=username, password=password,
            ini_path=path, apikey=api_key,
            timeout_opcional=GetParams("timeout_opcional")
        )
        token = orchestrator_service.get_authorization_token(verify=verify_ssl)
        server_ = orchestrator_service.server
        configFormObject = ConfigObject(
            token, server_, orchestrator_service.user,
            orchestrator_service.password, api_key, None, verify_ssl,
            timeout_opcional=GetParams("timeout_opcional")
        )
        res = configFormObject.post('/api/formData/all')
        if res.status_code != 200:
            raise Exception(configFormObject.response_error(res))
        if var_:
            SetVar(var_, True)
    except Exception as e:
        if var_:
            SetVar(var_, False)
        PrintException()
        raise e

if module not in ('Login', 'loginNOC', 'REFramework'):
    try:
        if configFormObject is None:
            raise Exception("Not logged in to Orchestrator")
    except NameError:
        raise Exception("Not logged in to Orchestrator")

if module == 'GetTasks':
    var_ = GetParams('result')

    try:
        res = request('POST', configFormObject.server_ + f'/api/tasks/list',
                            headers={'Authorization': "Bearer " + configFormObject.token}, proxies=None)
        
        res_ = res.json()
       
        if res.status_code == 200:
            array = []
            if 'data' in res_:
                for task in res_['data']:
                    array.append(task)
            SetVar(var_, array)
        else:
            raise Exception(res_['message'])
    except Exception as e:
        PrintException()
        raise e

if module == 'AddTask':
    name_ = GetParams('name') #OPCIONAL
    var_ = GetParams('result')
    key_ = GetParams('key')
    
    payload = {}
    
    if name_:
        payload['name'] = name_

    try:
        res = request('POST', configFormObject.server_ + f'/api/tasks/add',
                            json=payload,
                            headers={'Authorization': "Bearer " + configFormObject.token}, proxies=None)
        
    
        res_ = res.json()
        if res.status_code == 200:
            if var_:
                SetVar(var_, res_['success'])
            if key_:
                SetVar(key_, res_['data']['key'])
        else:
            SetVar(var_, res_['success'])
            raise Exception(res_['message'])
    except Exception as e:
        PrintException()
        raise e

if module == 'PriorityTask': #Listo
    priority_ = GetParams('priority')
    key_ = GetParams('task_key')
    var_ = GetParams('result')
    
    print(f"DEBUG - Recibido -> priority: {priority_} (tipo: {type(priority_)})")
    print(f"DEBUG - Recibido -> task_key: {key_}")
    print(f"DEBUG - Recibido -> result: {var_}")

    try:
        
        if priority_ is None or str(priority_).strip() == "":
            raise Exception("Priority is required")
        
        if str(priority_) == 'very_low':
            priority_value = 0
        else:
            priority_value = int(priority_)
        
        data = {'priority': priority_value}
        print("PAYLOAD ENVIADO:", data)
        res = request('POST', configFormObject.server_ + f'/api/tasks/{key_}/setPriority', json=data,
                            headers={'Authorization': "Bearer " + configFormObject.token}, proxies=None)
        res_ = res.json()
        if res.status_code == 200:
            if var_:
                SetVar(var_, res_['success'])
            if key_:
                SetVar(key_, res_['data']['key'])
        else:
            SetVar(var_, res_['success'])
            raise Exception(res_['message'])
    except Exception as e:
        PrintException()
        raise e

if module == 'AddTransaction': 
    task_key = GetParams('task_key')
    transaction = GetParams('transaction')
    headers = GetParams('headers')
    var_ = GetParams('result')
    
    transaction = eval(transaction)
    
    try:
        if headers and eval(headers):
            df = pd.DataFrame(transaction[1:], columns=transaction[0])
        else:
            df = pd.DataFrame(transaction)
        
        data = {}
        data['transaction'] = json.dumps(df.to_dict('records')[0])
        res = request('POST', configFormObject.server_ + f'/api/tasks/{task_key}/addTransaction', json=data,
                            headers={'Authorization': 'Bearer ' + configFormObject.token, 'Content-Type': 'application/json'}, proxies=configFormObject.proxies)
        
        res_ = res.json()
        if res.status_code == 200:
            if var_:
                SetVar(var_, res_['success'])
        else:
            raise Exception(res_['message'])

    except Exception as e:
        PrintException()
        raise e
        raise e

if module == 'AddTransactions': 
    task_key = GetParams('task_key')
    transactions = GetParams('transactions')
    headers = GetParams('headers')
    var_ = GetParams('result')

    transactions = eval(transactions)
    
    try:
        if headers and eval(headers):
            df = pd.DataFrame(transactions[1:], columns=transactions[0])
        else:
            df = pd.DataFrame(transactions)
        
        data = {}
        data['transactions'] = json.dumps(df.to_dict('records'))
        
        res = request('POST', configFormObject.server_ + f'/api/tasks/{task_key}/addTransactions', json=data,
                            headers={'Authorization': 'Bearer ' + configFormObject.token, 'Content-Type': 'application/json'}, proxies=configFormObject.proxies)
        
        res_ = res.json()
        if res.status_code == 200:
            if var_:
                SetVar(var_, res_['success'])
        else:
            raise Exception(res_['message'])
    except Exception as e:
        PrintException()
        raise e
    
if module == 'GetUnprocessedTransactions': #Listo
    task_key = GetParams('task_key')
    var_ = GetParams('result')

    try:
        res = request('POST', configFormObject.server_ + f'/api/tasks/{task_key}/getUnprocessedTransactions',
                            headers={'Authorization': "Bearer " + configFormObject.token, 'Content-Type': 'application/json'}, proxies=configFormObject.proxies)
        
        res_ = res.json()
        if res.status_code == 200:
            array = []
            if 'data' in res_:
                for transaction in res_['data']:
                    array.append(transaction)
            SetVar(var_, array)
        else:
            raise Exception(res_['message'])

    except Exception as e:
        PrintException()
        raise e

if module == 'SetStatus': #Revisar con Cori
    locked = GetParams('locked') #Checkbox (True/False)
    task_key = GetParams('task_key')
    transaction_id = GetParams('transaction_id')
    status_ = GetParams('status_')
    var_ = GetParams('result')

    # Normaliza a 0 / 1
    if isinstance(locked, str):
        locked = locked.strip().lower()
        locked_value = 1 if locked in ('true', '1', 'yes', 'y') else 0
    else:
        locked_value = 1 if locked else 0

    if not transaction_id:
        raise Exception("Transaction ID is needed.")
    try:
        data = {'transaction': transaction_id, 'status': status_, 'locked': locked_value}
        res = request('POST', configFormObject.server_ + f'/api/tasks/{task_key}/setTransactionStatus', json=data,
                            headers={'Authorization': "Bearer " + configFormObject.token, 'Content-Type': 'application/json'}, proxies=configFormObject.proxies)
        print("STATUS CODE:", res.status_code)
        res_ = res.json()
        if res.status_code == 200:
            if var_:
                SetVar(var_, res_.get('success', True))
        else:
            error_msg = res_.get('message', '')
            if "Transaction already locked" in error_msg:
                print("Proceed with the next transaction.")
                if var_:
                    SetVar(var_, False)
            else:
                raise Exception(error_msg)
    except Exception as e:
        PrintException()
        raise e
    
if module == 'SendAlert':
    token_ = GetParams('process_token')
    log_ = GetParams('message')
    var_ = GetParams('result')

    if not token_ or not log_:
        raise Exception('Missing Data')

    try:
        data = {'processToken': token_, 'message': log_}
        res = request('POST', configFormObject.server_ + '/api/rocketbot/alert', json=data,
                            headers={'Authorization': "Bearer " + configFormObject.token, 'content-type': 'application/json'}, proxies=configFormObject.proxies)
        res_ = res.json()
        if res.status_code == 200:
            if var_:
                SetVar(var_, res_['success'])
        else:
            if var_:
                SetVar(var_, res_['success'])
            raise Exception(res_['message'])

    except Exception as e:
        PrintException()
        raise e

if module == 'SendLog':
    instance_ = GetParams('process_instance')
    token_ = GetParams('process_token')
    log_ = GetParams('message')
    type_ = GetParams('type_') or 'info'
    if not token_ or not log_:
        raise Exception('Missing Data')

    try:
        data = {'processToken': token_, 'key': instance_, 'log': log_, 'type': type_}
        res = request('POST', configFormObject.server_ + '/api/rocketbot/log', json=data,
                            headers={'Authorization': "Bearer " + configFormObject.token, 'content-type': 'application/json'}, proxies=configFormObject.proxies)
        res_ = res.json()
        if res.status_code != 200:
            raise Exception(res_['message'])
    
    except Exception as e:
        PrintException()
        raise e

if module == "StopFramework":
    instance_ = GetParams('process_instance')
    token_ = GetParams('process_token')
    var_ = GetParams('result')

    try:
        data = {"instance": instance_, "process": token_, "stop_framework": 1}
        res = request('POST', configFormObject.server_ + '/api/robots/setFrameworkStatus', json=data,
                            headers={'Authorization': "Bearer " + configFormObject.token, 'content-type': 'application/json'}, proxies=configFormObject.proxies)
        
        res_ = res.json()
        if res.status_code == 200:
            if var_:
                SetVar(var_, True)
        else:
            SetVar(var_, False)
            raise Exception(res_['message'])

    except Exception as e:
        PrintException()
        raise e

if module == "ShouldStop":
    instance_ = GetParams('process_instance')
    token_ = GetParams('process_token')
    var_ = GetParams('result')

    try:
        res = configFormObject.post(
            '/api/robots/getFrameworkStatus',
            json_data={"instance": instance_, "process": token_}
        )
        res_ = res.json()
        if res.status_code == 200:
            if var_:
                SetVar(var_, True if res_['data'] == 1 else False)
        else:
            raise Exception(res_['message'])

    except Exception as e:
        PrintException()
        raise e

if module == "getData":
    name_ = GetParams("name")
    var_ = GetParams("result")
    process_token = GetParams("process_token")
    instance_key = GetParams("instance_key")
    extra_data = GetParams("extra_data")
    try:
        if not instance_key:
            try:
                instance_key = instance_key_ini
            except NameError:
                pass
        data = {'name': name_, 'instance': instance_key}
        if process_token:
            data['process'] = process_token
        response = configFormObject.post('/api/assets/get', data=data)
        payload = asset_payload_or_raise(
            response, var_, 'Unknown error retrieving the asset'
        )
        if 'data' not in payload:
            if var_:
                SetVar(var_, False)
            scope = 'global'
            if process_token and instance_key:
                scope = 'process "' + str(process_token) + '" and instance "' + str(instance_key) + '"'
            elif process_token:
                scope = 'process "' + str(process_token) + '"'
            raise Exception(
                'Asset "' + str(name_) + '" was not found or is not accessible for ' + scope + '. '
                'Verify that the Asset exists, was not deleted, and that the process/instance values are correct.'
            )
        asset = payload['data']
        if extra_data in (None, False, "False", "false", ""):
            result = asset['value']
        else:
            proc_token, inst_key = get_process_and_instance_keys(
                asset.get('process_id', 0), asset.get('instance_id', 0)
            )
            users = []
            for _u in asset.get('users', []):
                users.append(_u['email'])
            result = {
                'name': asset['name'], 'id': asset['id'],
                'type': asset['type'], 'value': asset['value'],
                'process_token': proc_token, 'instance_key': inst_key,
                'users': users
            }
        if var_:
            SetVar(var_, result)
    except Exception as e:
        PrintException()
        raise e

if module == "getAllData":
    var_ = GetParams("result")
    extra_data = GetParams("extra_data")
    try:
        response = configFormObject.post('/api/assets/list')
        payload = asset_payload_or_raise(
            response, var_, 'Failed to retrieve Assets'
        )
        if extra_data in (None, False, "False", "false", ""):
            result = [
                {'name': asset['name'], 'value': asset['value']}
                for asset in payload.get('data', [])
            ]
            for asset in result:
                SetVar(asset['name'], asset['value'])
        else:
            result = []
            for asset in payload.get('data', []):
                process = asset.get('process')
                instance = asset.get('instance')
                result.append({
                    'name': asset['name'], 'id': asset['id'],
                    'type': asset['type'], 'value': asset['value'],
                    'process_token': process.get('token') if process else None,
                    'instance_key': instance.get('key') if instance else None,
                    'users': [user['email'] for user in asset.get('users', [])]
                })
        if var_:
            SetVar(var_, result)
    except Exception as e:
        PrintException()
        raise e

if module in ("addAsset", "editData"):
    result_var = GetParams("result")
    process_token = GetParams("process_token")
    instance_key = GetParams("instance_key")
    try:
        is_none = lambda value: isinstance(value, str) and value.strip().upper() == 'NONE'
        raw_name = GetParams("name")
        validate_asset_name(raw_name, required=(module == "addAsset"))

        current_asset = None
        asset_id = None
        if module == "editData":
            asset_id = GetParams("Asset_id")
            if not asset_id:
                if result_var:
                    SetVar(result_var, False)
                raise Exception("Asset ID is required to edit an asset")
            try:
                current_asset = configFormObject.get_asset_by_id(asset_id)
            except Exception:
                if result_var:
                    SetVar(result_var, False)
                raise

        raw_users = GetParams("users")
        raw_type = GetParams("type_")
        raw_value = GetParams("value")

        if module == "editData" and raw_users in (None, ""):
            user_mails = configFormObject.asset_user_mails(current_asset)
        elif module == "editData" and is_none(raw_users):
            user_mails = []
        else:
            user_mails = get_user_mails(raw_users)

        if module == "editData":
            if is_none(process_token):
                if instance_key and not is_none(instance_key):
                    raise Exception("An instance cannot be specified without a process")
                process_id, instance_id = 0, 0
            elif process_token:
                process_id, instance_id = get_process_and_instance_id(
                    process_token, None if is_none(instance_key) else instance_key
                )
            elif is_none(instance_key):
                process_id, instance_id = current_asset.get('process_id', 0), 0
            elif instance_key:
                process = current_asset.get('process')
                current_token = process.get('token') if process else None
                process_id, instance_id = get_process_and_instance_id(current_token, instance_key)
            else:
                process_id = current_asset.get('process_id', 0)
                instance_id = current_asset.get('instance_id', 0)
        else:
            process_id, instance_id = get_process_and_instance_id(
                None if is_none(process_token) else process_token,
                None if is_none(instance_key) else instance_key
            )

        data = {
            'name': raw_name or (current_asset.get('name') if current_asset else None),
            'type': raw_type or (current_asset.get('type') if current_asset else "text"),
            'value': raw_value if raw_value not in (None, "") else (
                current_asset.get('value') if current_asset else raw_value
            ),
            'process_id': process_id,
            'instance_id': instance_id,
            'users': user_mails
        }
        endpoint = '/api/assets/add'
        if module == "editData":
            data['id'] = asset_id
            endpoint = '/api/assets/edit'
        response = configFormObject.post(endpoint, json_data=data)
        payload = asset_payload_or_raise(
            response, result_var, 'Failed to save Asset'
        )
        if result_var:
            SetVar(result_var, True)
    except Exception as e:
        if result_var:
            SetVar(result_var, False)
        PrintException()
        raise e

if module == "deleteAsset":
    result_var = GetParams("result")
    asset_id = GetParams("Asset_id")
    try:
        if not asset_id:
            if result_var:
                SetVar(result_var, False)
            raise Exception("Asset ID is required to delete an asset")
        response = configFormObject.post('/api/assets/delete', json_data={'id': int(asset_id)})
        payload = asset_payload_or_raise(
            response, result_var, 'Failed to delete Asset'
        )
        if result_var:
            SetVar(result_var, True)
    except Exception as e:
        PrintException()
        raise e