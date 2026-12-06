            )

            c1, c2, c3 = st.columns(3)

            c1.metric(
                "Contacts Found",
                f"{total_contacts:,}"
            )

            c2.metric(
                "IT Personas",
                f"{qualified_count:,}"
            )

            qualification_rate = (
                qualified_count
                / total_contacts
                * 100
                if total_contacts
                else 0
            )

            c3.metric(
                "Qualification Rate",
                f"{qualification_rate:.1f}%"
            )

            display_columns = [
                "Name",
                "Current Title",
                "Persona",
                "Department",
                "Seniority",
                "Company",
                "Employee City",
                "Employee State",
                "Employee Country",
                "LinkedIn",
                "LinkedIn ID",
                "Contact ID",
                "Reason",
            ]

            display_columns = [
                col
                for col in display_columns
                if col in it_personas_df.columns
            ]

            st.dataframe(
                it_personas_df[
                    display_columns
                ],
                use_container_width=True,
                hide_index=True
            )

            # =================================================
            # PERSONA CSV
            # =================================================

            csv_data = (
                it_personas_df
                .to_csv(
                    index=False
                )
                .encode("utf-8")
            )

            st.download_button(
                "⬇️ Download IT Personas CSV",
                csv_data,
                file_name=(
                    "lusha_it_personas.csv"
                ),
                mime="text/csv",
                use_container_width=True,
            )

            # =================================================
            # PERSONA EXCEL
            # =================================================

            try:

                from io import BytesIO

                output = BytesIO()

                with pd.ExcelWriter(
                    output,
                    engine="openpyxl"
                ) as writer:

                    it_personas_df.to_excel(
                        writer,
                        index=False,
                        sheet_name="IT Personas"
                    )

                st.download_button(
                    "⬇️ Download IT Personas Excel",
                    output.getvalue(),
                    file_name=(
                        "lusha_it_personas.xlsx"
                    ),
                    mime=(
                        "application/vnd.openxmlformats-"
                        "officedocument.spreadsheetml.sheet"
                    ),
                    use_container_width=True,
                )

            except Exception:

                st.caption(
                    "Excel export unavailable; "
                    "CSV export is available."
                )


# ============================================================
# BULK MODE
# ============================================================

st.divider()

render_bulk_processing()
