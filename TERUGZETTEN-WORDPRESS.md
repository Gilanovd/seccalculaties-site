# Oude WordPress-site terugzetten

Handleiding voor als de nieuwe website van seccalculaties.nl niet goed werkt en de oude
WordPress-site weer online moet. Hier is geen Claude voor nodig.

## Hoe het in elkaar zit

- De **oude WordPress-site** staat nog gewoon bij Yourwebhoster (hostingpakket "Premium webhosting").
  Er is niets verwijderd. Hij is alleen niet meer bereikbaar op seccalculaties.nl.
- De **nieuwe site** staat bij GitHub (account Gilanovd, project seccalculaties-site).
- Welke van de twee bezoekers zien, bepaalt de **DNS** van het domein: een soort adresboek
  dat zegt naar welke server seccalculaties.nl wijst. Terugzetten = het adresboek terugzetten.
- De **mail** (info@seccalculaties.nl) loopt altijd via Yourwebhoster en verandert in geen van beide gevallen.

## De oude WordPress-site weer online zetten

De DNS kan bij dit pakket alleen door Yourwebhoster zelf worden aangepast. Stuur daarom een ticket:

1. Ga naar https://client.yourwebhoster.eu en log in.
2. Klik op **Ondersteuning** > **Ticket openen**.
3. Plak deze tekst:

   > Graag de DNS van seccalculaties.nl terugzetten naar ons hostingpakket:
   > - het A-record van seccalculaties.nl weer naar **46.249.37.170** (en de vier GitHub-adressen
   >   185.199.108.153, 185.199.109.153, 185.199.110.153 en 185.199.111.153 verwijderen);
   > - www.seccalculaties.nl weer als CNAME naar **seccalculaties.nl** (in plaats van gilanovd.github.io);
   > - en het SSL-certificaat voor seccalculaties.nl en www opnieuw laten aanmaken in Plesk.
   > De mail-records graag ongewijzigd laten.

4. Na hun aanpassing duurt het enkele minuten tot een paar uur voordat iedereen de oude site weer ziet.

Hoeft de nieuwe site daarna niet meer: zet hem bij GitHub uit via
Settings > Pages > (bij "Custom domain" het domein leegmaken). Dat is niet verplicht.

## Is de WordPress-site zelf kapot?

Er is op 13 december 2026 een back-up gemaakt van de WordPress-site (bestanden en database, zonder mail).

1. Ga naar https://client.yourwebhoster.eu > **Diensten** > **Premium webhosting** > **Aanmelden bij Plesk**.
2. Klik rechts op **Backup & Restore**.
3. Klik op de back-up met de opmerking "WordPress-site voor overstap naar nieuwe website".
4. Kies **Restore** (terugzetten) en bevestig.

Lukt dit niet, vraag Yourwebhoster via een ticket om "de back-up van 13-12-2026 in Plesk terug te zetten".

## De gegevens van vóór de overstap (13-12-2026)

Voor als iemand precies wil weten hoe het was:

| Naam | Type | Waarde |
|---|---|---|
| seccalculaties.nl | A | 46.249.37.170 |
| www.seccalculaties.nl | CNAME | seccalculaties.nl |
| ftp.seccalculaties.nl | CNAME | seccalculaties.nl |
| mail.seccalculaties.nl | A | 46.249.37.170 |
| webmail.seccalculaties.nl | A | 46.249.37.170 |
| seccalculaties.nl | MX (10) | mail.seccalculaties.nl |
| seccalculaties.nl | TXT | v=spf1 include:mxo.ispnoc.eu +a +mx +a:p001.dro.ispnoc.eu -all |
| Naamservers | NS | ns1.ispnoc.eu, ns2.ispnoc.net |
