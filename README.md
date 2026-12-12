# simple_web_fuzzer
Uses Python3 (all native libraries), native curl, and swappable config files to fuzz web applications. Supports word lists.

## files
- `fuzzer.py`: main script. uses only two arguments to define the config file and curl file
- `curl_example.py`: text file containing the custom curl command tailored to your target. Word/string placeholders are encouraged to be entered in all-caps.
- `config_example.py`: example config file to define placeholders and the corresponding wordlist or string
- 

## usage

guide to arguments: 

```bash
python3 fuzzer.py -h
```
```text
Simple web fuzzer. Other parameters are defined in the json config file.

positional arguments:
  config_file    Name of Configuration file.
  curl_file      Name of text file containing curl template.
  exclude_regex  Exclusive regex to ignore certain STDOUTs
```

In this example, a web application is found to have an SSRF vulnerability in which we can probe all of the server's TCP ports. We are excluding any stdout containing the word "failed". **The "port_numbers.txt" wordlist is not included**.

```bash
python3 fuzzer.py config_example.json curl_example.txt "failed"
```

## stdout with gzip compression

All curl stdout staring with a gzip magic byte signature is decompressed automatically.
