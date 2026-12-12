import re
import subprocess
import json
import argparse
import gzip


def import_config_variables(filepath):
    with open(filepath,"r") as file:
        data = json.load(file)
    return data

# let's change the binary piece only search for anything in quotes after '--data-binary'
def get_curl_subprocess(curl_filename):
    curl_post = []
    binary_payload = None
    data_binary_included = False
    with open(curl_filename,'r') as curl_file:
        for curl_line in curl_file:
            argument_switch_list = re.findall(r'^[ ]*(curl|-[a-zA-Z]|--[a-zA-Z-]+)',curl_line)
            if argument_switch_list != []:
                curl_post.append(argument_switch_list[0])
            # get argument after the argument
            argument = re.findall(r"('.*'|POST)[ ]*\\*$",curl_line)
            # if the parameter is "--data-binary", append "@-" and set data_binary boolean to True
            if argument_switch_list != [] and "--data-binary" in argument_switch_list[0]:
                data_binary_included = True
                curl_post.append("@-")
                if argument != []:
                    binary_payload = ((argument[0].strip("'")).replace('\\n','\n')).replace('\\r','\r')
            else:
                if argument != []:
                    if data_binary_included and binary_payload in [None,""," "]:
                        binary_payload = ((argument[0].strip("'")).replace('\\n','\n')).replace('\\r','\r')
                    else:
                        curl_post.append(argument[0].strip("'"))
    return curl_post,binary_payload

#for string replacement
def replace_with_string(template_text, holder_word, replacement_string):
    if isinstance(template_text,str) and isinstance(holder_word,str) and isinstance(replacement_string,str):
        if re.search(rf'{holder_word}', template_text):
            template_text = re.sub(rf'{holder_word}', lambda m: replacement_string, template_text)
    return template_text

# for binary replacement
def replace_with_binary(template, holder, replacement):
    if not isinstance(replacement,bytes):
        replacement = replacement.encode("utf-8")
    if isinstance(replacement,bytes) and isinstance(template,bytes) and isinstance(holder,str):
        holder_bytes = holder.encode("utf-8")
        template = re.sub(holder_bytes, lambda m: replacement, template)
    return template

def send_request(subprocess_curl, binary_payload=None):
    curl_response = None
    if binary_payload not in [None,""," ",b"",b" "]:
        curl_response = subprocess.run(subprocess_curl, input=binary_payload, capture_output=True, text=False)
    else:
        curl_response = subprocess.run(subprocess_curl, capture_output=True, text=False)
    # we only want the standard output
    standard_output = curl_response.stdout

    # If output contains gzip magic bytes, decompress. Otherwise, return output as-is
    if standard_output.hex()[:4] == '1f8b':
        standard_output = gzip.decompress(standard_output)

    return standard_output

def main():
    try:

        parser = argparse.ArgumentParser(description="Simple web fuzzer. Other parameters are defined in 'config.json'.")
        parser.add_argument("config_file", type=str, help="Name of Configuration file.")
        parser.add_argument("curl_file", type=str, help="Name of text file containing curl template.")
        parser.add_argument("exclude_regex", type=str, help="Exclusive regex to ignore certain STDOUTs")

        # make the curl file and config files separate arguments
        args = parser.parse_args()
        config_file = args.config_file
        curl_filename = args.curl_file
        exclude_regex = args.exclude_regex
        #get config file data in json format
        request_config = import_config_variables(config_file)
        #get the curl subprocess and binary payload from a list:
        curl_subprocess, binary_payload = get_curl_subprocess(curl_filename)
        # replace placeholder words in text part of query with
        for string_placeholder in request_config["strings"]:
            for index, subprocess_item in enumerate(curl_subprocess):
                curl_subprocess[index] = replace_with_string(subprocess_item, string_placeholder["placeholder"], string_placeholder["replacement"])
            binary_payload = replace_with_string(binary_payload, string_placeholder["placeholder"], string_placeholder["replacement"])

        # print(curl_subprocess)
        # print('--------')
        # print(binary_payload)

        wordlist = None
        try:
            wordlist = request_config["wordlist"]
        except:
            print("no wordlist defined")
        if wordlist:
            print("we have a wordlist!")
            with open(wordlist["filename"],"r", encoding="utf-8") as wordlist_file:
                for wordlist_word in wordlist_file:
                    curl_subprocess_to_send = []
                    binary_payload_to_send = None
                    for index, subprocess_item in enumerate(curl_subprocess):
                        curl_subprocess_to_send.append(replace_with_string(subprocess_item, wordlist["placeholder"], wordlist_word.strip()))
                    # add condition for the binary piece, if applicable
                    binary_payload_to_send = replace_with_string(binary_payload, wordlist["placeholder"], wordlist_word.strip())
                    # process upload, saving response to a variable
                    curl_response = send_request(curl_subprocess_to_send, binary_payload_to_send)
                    if not re.search(exclude_regex, curl_response.decode('utf-8')):
                        print(curl_subprocess_to_send)
                        print(binary_payload_to_send)
                        print(curl_response.decode('utf-8'))
                    #print(curl_response)
        else:
            # skip nonexistent wordlist and send a request, saving data output to variable
            curl_response = send_request(curl_subprocess, binary_payload)
            # some sites return gzip-compressed responses
            # probably check below for the gzip magic byte: '1f8b'

            if not re.search(exclude_regex, curl_response.decode("utf-8")):
                print(curl_subprocess)
                print(binary_payload)
                print(curl_response.decode("utf-8"))

        # If we ever need a dynamic wordlist of sorts, we need to merge them to a csv and work off of that.

        print("Fuzzing complete!")

    except SystemExit as e:
        if e.code != 0:
            print(str(e))
            raise

# ensure script is executed directly instead of being a module for another file
# The dunder, "__name__" determines execution context
if __name__ == "__main__":
    main()
